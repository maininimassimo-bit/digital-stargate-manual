from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import asin, cos, radians, sin, sqrt, degrees
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


HERE = Path(__file__).parent
PLAN = "4c55f3504a1ae9c4ebe37cce3ae6304bfb9f077363f136b4ddd3c313bedfa4a6"
FIELDS = ["md5sum", "archive_filename", "instrument", "proc_type", "prod_type", "proposal",
          "dateobs_center", "exposure", "ra_center", "dec_center", "ifilter", "release_date", "caldat"]
BANDS = {"g": "g DECam SDSS c0001 4720.0 1520.0", "r": "r DECam SDSS c0002 6415.0 1480.0"}
NAME = re.compile(r"(c4d_\d{6}_\d{6})_(ooi|ood)_([gr])_(v\d+)\.fits\.fz")
KIND = {"ooi": "image", "ood": "dqmask"}


def encode(record):
    return (json.dumps(record, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def save(path, raw):
    if path.exists():
        assert path.read_bytes() == raw, path.name
    else:
        with path.open("xb") as file:
            file.write(raw)


def utc(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def angular(a, b):
    d1, d2, dra = map(radians, (a["dec_center"], b["dec_center"], b["ra_center"]-a["ra_center"]))
    h = sin((d2-d1)/2)**2 + cos(d1)*cos(d2)*sin(dra/2)**2
    return degrees(2*asin(sqrt(h)))


def scan(plan, capture, field, band):
    ra, dec = plan["fields"][field]
    span = plan["halfWidthDeg"]
    spec = {"outfields": FIELDS, "search": [
        ["instrument", "decam"], ["proc_type", "instcal"], ["ifilter", BANDS[band]],
        ["exposure", *plan["exposureSeconds"]],
        ["ra_center", round(ra-span, 6), round(ra+span, 6)],
        ["dec_center", round(dec-span, 6), round(dec+span, 6)],
    ]}
    request = HERE / f"{field}-{band}.request.json"
    response = HERE / f"{field}-{band}.reply.json"
    if capture:
        save(request, encode(spec))
        if not response.exists():
            http = Request(plan["endpoint"], data=request.read_bytes(),
                           headers={"Content-Type": "application/json", "User-Agent": "DigitalStarGate/BKL046"})
            with urlopen(http, timeout=30) as reply:
                target = urlsplit(reply.url)
                assert reply.status == 200 and target.scheme == "https" and target.hostname == "astroarchive.noirlab.edu"
                raw = reply.read(5000001)
            assert len(raw) <= 5000000
            assert isinstance(json.loads(raw), list)
            save(response, raw)
    request_raw, reply_raw = request.read_bytes(), response.read_bytes()
    assert request_raw == encode(spec)
    payload = json.loads(reply_raw)
    assert 1 <= len(payload) < 2500 and "HEADER" in payload[0]
    assert payload[0]["PARAMETERS"]["json_payload"] == spec
    by_exposure = defaultdict(lambda: defaultdict(dict))
    excluded_rows = 0
    for row in payload[1:]:
        assert row["instrument"] == "decam" and row["proc_type"] == "instcal" and row["ifilter"] == BANDS[band]
        match = NAME.fullmatch(PurePosixPath(row["archive_filename"]).name)
        if not match:
            continue
        visit, kind, archived_band, revision = match.groups()
        assert KIND[kind] == row["prod_type"] and archived_band == band
        assert re.fullmatch(r"[a-f0-9]{32}", row["md5sum"])
        if row["proposal"] in plan["excludedProgrammes"]:
            excluded_rows += 1
            continue
        if not row["release_date"] or utc(row["release_date"]).date().isoformat() > plan["releaseCutoff"]:
            continue
        assert plan["exposureSeconds"][0] <= row["exposure"] <= plan["exposureSeconds"][1]
        key = (visit, revision, *(row[name] for name in
                ("proposal", "dateobs_center", "exposure", "ra_center", "dec_center", "caldat")))
        by_exposure[key][kind][row["md5sum"]] = row
    exposures = []
    for key, group in sorted(by_exposure.items()):
        if not all(len(group.get(kind, ())) == 1 for kind in KIND):
            continue
        sci, dq = (next(iter(group[kind].values())) for kind in KIND)
        assert sci["md5sum"] != dq["md5sum"]
        exposures.append({"visit": key[0], "revision": key[1], "sci": sci, "dq": dq})
    return exposures, {"rows": len(payload)-1, "excludedProgrammeRows": excluded_rows,
                       "completeExposures": len(exposures),
                       "requestSha256": sha256(request_raw).hexdigest(),
                       "replySha256": sha256(reply_raw).hexdigest()}


def rank(row):
    return (row["seconds"], row["separationDegrees"], row["field"], row["programme"],
            row["g"]["visit"], row["r"]["visit"], row["g"]["revision"], row["r"]["revision"],
            row["g"]["sci"]["md5sum"], row["r"]["sci"]["md5sum"])


def candidates(plan, field, g_set, r_set):
    by_match = defaultdict(list)

    def match(row):
        sci = row["sci"]
        return sci["proposal"], utc(sci["dateobs_center"]).date(), sci["caldat"], sci["exposure"]

    for r in r_set:
        by_match[match(r)].append(r)
    for g in g_set:
        for r in by_match[match(g)]:
            ga, ra = g["sci"], r["sci"]
            seconds = abs((utc(ga["dateobs_center"])-utc(ra["dateobs_center"])).total_seconds())
            separation = angular(ga, ra)
            if seconds <= plan["maxSeparationSeconds"] and separation <= plan["maxCentreSeparationDeg"]:
                yield {"field": field, "night": utc(ga["dateobs_center"]).date().isoformat(),
                       "programme": ga["proposal"], "seconds": seconds, "separationDegrees": separation,
                       "g": g, "r": r}


def main(mode, destination):
    assert mode in ("capture", "replay")
    raw = (HERE / "protocollo.json").read_bytes()
    assert sha256(raw).hexdigest() == PLAN
    plan = json.loads(raw)
    tasks = [(field, band) for field in plan["fields"] for band in BANDS]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = dict(zip(tasks, pool.map(lambda task: scan(plan, mode=="capture", *task), tasks), strict=True))
    all_pairs = []
    for field in plan["fields"]:
        all_pairs.extend(candidates(plan, field, results[field, "g"][0], results[field, "r"][0]))
    best = {}
    for pair in sorted(all_pairs, key=rank):
        best.setdefault((pair["field"], pair["programme"], pair["night"]), pair)
    chosen = []
    if best:
        first, *others = best.values()
        chosen.append(first)
        independent = next((p for p in others if p["field"] != first["field"]
                            and p["programme"] != first["programme"]), None)
        if independent is not None:
            chosen.append(independent)
    assert all(row["programme"] not in plan["excludedProgrammes"] for row in chosen)
    report = {"schema": "BKL046_DECAM_PROSPECTIVE_METADATA_RESULT_V1", "protocolSha256": PLAN,
              "archiveQueries": {f"{field}-{band}": results[field, band][1] for field, band in tasks},
              "allEligiblePairs": len(all_pairs), "rankedPairsPerNight": list(best.values()),
              "selected": chosen, "pixelsRead": False, "nativeStarted": False, "scientificClosures": 0}
    save(Path(destination), encode(report))


if __name__ == "__main__":
    main(*sys.argv[1:])

