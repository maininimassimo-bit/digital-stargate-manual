from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).parent
PLAN = "ff753a3ee7e9fa1e2593a97fb970682b5d5fde1db86199789bde7c6a24855062"


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def namespaces(plan, folder):
    name = folder / "cerca.py"
    source = read(name, plan["finderSha256"]).decode()
    before = '["ra_center", round(ra-span, 6), round(ra+span, 6)]'
    after = '["ra_center", *plan["raRanges"][field]]'
    assert source.count(before) == 1
    lib = {"__file__": str(HERE / name.name), "__name__": "pinned_archive_search"}
    exec(compile(source.replace(before, after), str(name), "exec"), lib)
    return lib


def regions(fields, span):
    output = {}
    labels = {}
    ra_ranges = {}
    for field, (ra, dec) in fields.items():
        low, high = round(ra-span, 6), round(ra+span, 6)
        pieces = {
            field: [max(low, 0), min(high, 360)],
        }
        if high > 360:
            pieces[field+"-wrap"] = [0, round(high-360, 6)]
        if low < 0:
            pieces[field+"-wrap"] = [round(low+360, 6), 360]
        for tag, bounds in pieces.items():
            output[tag] = (ra, dec)
            labels[tag] = field
            ra_ranges[tag] = bounds
    return output, labels, ra_ranges


def run(mode, path):
    assert mode in ("capture", "replay")
    plan = json.loads(read(HERE / "protocollo.json", PLAN))
    predecessor = HERE.parent / "BKL046-DECam-nuovi-campi-v437"
    first, = json.loads(read(predecessor / "riscontro.json", plan["priorResultSha256"]))["selected"]
    assert first["field"] == "NGC7793"
    lib = namespaces(plan, predecessor)
    boxes, fields, ranges = regions(plan["fields"], plan["halfWidthDeg"])
    scan_plan = dict(plan, fields=boxes, raRanges=ranges)
    jobs = [(tag, band) for tag in boxes for band in lib["BANDS"]]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda job: lib["scan"](scan_plan, mode == "capture", *job), jobs))
    exposures = defaultdict(dict)
    index = {}
    for (tag, band), (rows, receipt) in zip(jobs, results, strict=True):
        index[f"{tag}-{band}"] = receipt
        group = exposures[fields[tag], band]
        for row in rows:
            key = row["sci"]["md5sum"], row["dq"]["md5sum"]
            assert group.setdefault(key, row) == row
    pairs = sorted((row for field in plan["fields"] for row in lib["candidates"](
                   plan, field, exposures[field, "g"].values(), exposures[field, "r"].values())),
                   key=lib["rank"])
    nightly = {}
    for row in pairs:
        slot = row["field"], row["programme"], row["night"]
        nightly.setdefault(slot, row)
    second = [row for row in nightly.values() if row["field"] == first["field"] and row["night"] != first["night"]]
    fallback = [row for row in nightly.values() if row["field"] != first["field"]
                and row["programme"] != first["programme"]]
    selected = second[0] if second else fallback[0] if fallback else None
    outcome = ("SECOND_NIGHT_SAME_FIELD" if second else "DIFFERENT_FIELD_ONLY" if fallback else "NO_NEW_PAIR")
    report = {"schema": "BKL046_DECAM_PROSPECTIVE_SECOND_NIGHT_RESULT_V1", "protocolSha256": PLAN,
              "archiveQueries": index, "observationCounts": {f"{f}-{b}": len(rows) for (f, b), rows in exposures.items()},
              "raRanges": ranges, "priorField": first["field"], "priorNight": first["night"],
              "allEligiblePairs": len(pairs), "rankedNightPairs": list(nightly.values()),
              "secondNightCandidates": len(second), "differentFieldCandidates": len(fallback), "selection": outcome,
              "candidate": selected, "pixelsRead": False, "scientificClosures": 0}
    lib["save"](Path(path), lib["encode"](report))


if __name__ == "__main__":
    run(*sys.argv[1:])

