import csv
from collections import Counter
from hashlib import sha256
from io import StringIO
import json
from math import isfinite
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen


HERE = Path(__file__).parent
BANDS = ("g", "r")


def checked(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def rows(raw):
    return list(csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline="")))


def cohort(plan):
    root = Path(plan["catalogue"])
    historical = json.loads(checked(root / "riscontro.json", plan["catalogueResultSha256"]))
    seen = set()
    for ccd, summary in historical["countsByCCD"].items():
        raw = checked(root / ccd / "catalogo.csv", summary["replySha256"])
        data = rows(raw)
        sources = Counter(row["source_id"] for row in data)
        objects = Counter(row["coadd_object_id"] for row in data)
        qualified = set()
        for row in data:
            sid, oid = row["source_id"], row["coadd_object_id"]
            phot = tuple(float(row[b]) for b in BANDS)
            errs = tuple(float(row["e"+b]) for b in BANDS)
            if (sources[sid] == objects[oid] == 1 and 0 <= float(row["distance"]) <= 1
                and int(row["class"]) in (0, 1)
                and all(0 <= int(row["f"+b]) <= 3 for b in BANDS)
                and all(isfinite(x) and 10 < x < 25 for x in phot)
                and all(0 < e <= .05 for e in errs)):
                qualified.add(oid)
        if len(qualified) != summary["qualified"] or qualified & seen:
            raise ValueError("DELVE cohort differs")
        seen.update(qualified)
    if len(seen) != 294 or any(not oid.isdecimal() for oid in seen):
        raise ValueError("DELVE IDs differ")
    return seen


def query(plan, expected, mode):
    sql = ("SELECT quick_object_id, expnum_g, expnum_r, nepochs_g, nepochs_r "
           "FROM delve_dr2.objects WHERE quick_object_id IN (" +
           ",".join(sorted(expected, key=int)) + ") ORDER BY quick_object_id")
    spec = sql.encode()
    request_file, response_file = HERE / "consulta.sql", HERE / "risposta.csv"
    if mode == "capture":
        params = urlencode({"ofmt": "csv", "async": "False", "sql": sql})
        request = Request(plan["endpoint"]+"?"+params,
                          headers={"X-DL-AuthToken": "anonymous.0.0.anon_access"})
        with urlopen(request, timeout=40) as response:
            if response.status != 200:
                raise ValueError("Catalogue HTTP status")
            value = response.read(500001)
        if len(value) > 500000:
            raise ValueError("Catalogue response too large")
    else:
        if request_file.read_bytes() != spec:
            raise ValueError("Catalogue query differs")
        value = response_file.read_bytes()
    data = rows(value)
    required = {"quick_object_id", "expnum_g", "expnum_r", "nepochs_g", "nepochs_r"}
    if len(data) != len(expected) or set(data[0]) != required or {r["quick_object_id"] for r in data} != expected:
        raise ValueError(f"Catalogue response differs in shape. Bytes={len(value)}, rows={len(data)}")
    records = {b: [(int(row["expnum_"+b]), int(row["nepochs_"+b])) for row in data] for b in BANDS}
    if any(exp < 1 or epoch < 1 for group in records.values() for exp, epoch in group):
        raise ValueError("Invalid catalogue exposures")
    if mode == "capture":
        for path, raw in ((request_file, spec), (response_file, value)):
            with path.open("xb") as stream:
                stream.write(raw)
    return records, sha256(spec).hexdigest(), sha256(value).hexdigest()


def compare(plan, records):
    result = {}
    exposure_ids = set()
    for version, manifest in plan["exposureManifests"].items():
        entries = json.loads(checked(Path(manifest["file"]), manifest["sha256"]))
        result[version] = {}
        for night, products in entries["filesByNight"].items():
            bands = {}
            for band in BANDS:
                exp = products[band+"-sci"]["identity"]["EXPNUM"]
                if exp in exposure_ids:
                    raise ValueError("Target exposure repeated")
                exposure_ids.add(exp)
                hits = [(best, n) for best, n in records[band] if best == exp]
                bands[band] = {"exposure": exp, "bestMatches": len(hits),
                               "oneEpochMatches": sum(n == 1 for _, n in hits),
                               "multiepochMembershipUnresolved": sum(n != 1 for _, n in records[band])}
            result[version][night] = {"laterThanPaper": night > plan["paperDateUtc"], "bands": bands}
    if len(exposure_ids) != 24:
        raise ValueError("Target exposure count differs")
    return result


def main(mode, output):
    if mode not in ("capture", "replay"):
        raise ValueError("Invalid mode")
    raw = (HERE / "protocollo.json").read_bytes()
    plan = json.loads(raw)
    stars = cohort(plan)
    records, request_pin, response_pin = query(plan, stars, mode)
    result = {"schema": "BKL046_DELVE_REFERENCE_PROVENANCE_RESULT_V1",
              "protocolSha256": sha256(raw).hexdigest(), "requestSha256": request_pin,
              "responseSha256": response_pin, "qualifiedObjects": len(stars),
              "catalogue": {band: {"bestExposureCounts": dict(Counter(exp for exp, _ in group)),
                                   "epochCountHistogram": dict(Counter(epoch for _, epoch in group))}
                            for band, group in records.items()},
              "cases": compare(plan, records), "completeMembershipAvailable": False,
              "scientificClosures": 0, "nativeStarted": False}
    with (HERE / output).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
