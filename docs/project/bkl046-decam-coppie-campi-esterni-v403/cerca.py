from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import sys
from urllib.request import Request, urlopen

HERE = Path(__file__).parent
PLAN = "a6ac4294a6dcadb29feae497b5456fc5c37bdeca29146718ff2e8aa587ae1c54"
FIELDS = ["md5sum", "archive_filename", "instrument", "proc_type", "prod_type", "proposal",
          "dateobs_center", "exposure", "ra_center", "dec_center", "ifilter", "release_date", "caldat"]
FILENAME = re.compile(r"(c4d_\d{6}_\d{6})_(ooi|ood)_([gr])_(v\d+)\.fits\.fz")
KIND = {"ooi": "image", "ood": "dqmask"}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(raw)


def publish(path, raw):
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f"Existing evidence differs: {path.name}")
    else:
        with path.open("xb") as file:
            file.write(raw)


def utc(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def find_pair(item, plan, capture):
    field, visit, anchor = item
    sci = anchor["sci"]
    start = utc(sci["dateobs_center"])
    dates = [(start - timedelta(days=1)).date().isoformat(), start.date().isoformat()]
    times = [(start + timedelta(minutes=m)).isoformat() for m in (-20, 20)]
    sky = [[key, round(sci[key] - .6, 6), round(sci[key] + .6, 6)]
           for key in ("ra_center", "dec_center")]
    spec = {"outfields": FIELDS, "search": [["instrument", "decam"], ["proc_type", "instcal"],
            ["proposal", sci["proposal"]], ["caldat", *dates], ["dateobs_center", *times], *sky]}
    payload = canonical(spec)
    request_file = HERE / (visit + ".request.json")
    reply_file = HERE / (visit + ".reply.json")
    if capture:
        publish(request_file, payload)
        if not reply_file.exists():
            request = Request(plan["endpoint"], data=payload,
                              headers={"Content-Type": "application/json", "User-Agent": "DigitalStarGate/BKL046"})
            with urlopen(request, timeout=32) as response:
                raw = response.read(4000001)
            assert len(raw) <= 4000000
            publish(reply_file, raw)
    assert request_file.read_bytes() == payload
    raw = reply_file.read_bytes()
    reply = json.loads(raw)
    assert isinstance(reply, list) and 1 <= len(reply) <= 250 and "HEADER" in reply[0]
    assert reply[0]["PARAMETERS"]["json_payload"] == spec
    by_id = {row["md5sum"]: row for row in reply[1:]}
    for label, kind in (("sci", "image"), ("dq", "dqmask")):
        found = by_id.get(anchor[label]["md5sum"])
        assert found is not None, f"R anchor missing: {visit} {kind}"
        assert found["archive_filename"] == anchor[label]["archive_filename"] and found["prod_type"] == kind
    groups = {}
    for row in reply[1:]:
        assert row["instrument"] == "decam" and row["proc_type"] == "instcal" and row["proposal"] == sci["proposal"]
        match = FILENAME.fullmatch(PurePosixPath(row["archive_filename"]).name)
        if not match or match[3] != "g":
            continue
        key = (match[1], match[4], *(row[name] for name in
               ("dateobs_center", "exposure", "ifilter", "ra_center", "dec_center")))
        assert row["prod_type"] == KIND[match[2]] and re.fullmatch("[a-f0-9]{32}", row["md5sum"])
        assert abs((utc(row["dateobs_center"]) - start).total_seconds()) <= 1200
        if row["release_date"] and utc(row["release_date"]).date().isoformat() <= plan["releaseCutoff"]:
            groups.setdefault(key, {}).setdefault(match[2], {})[row["md5sum"]] = row
    candidates = []
    for key, group in sorted(groups.items()):
        if not all(len(group.get(label, {})) == 1 for label in KIND):
            continue
        g_sci, g_dq = (next(iter(group[kind].values())) for kind in KIND)
        assert g_sci["md5sum"] != g_dq["md5sum"]
        candidates.append({"visit": key[0], "version": key[1],
                           "separationSeconds": abs((utc(key[2]) - start).total_seconds()),
                           "sci": g_sci, "dq": g_dq})
    return {"field": field, "rVisit": visit, "r": anchor, "positiveAnchor": True, "rows": len(reply) - 1,
            "requestSha256": sha256(payload).hexdigest(), "replySha256": sha256(raw).hexdigest(),
            "gCandidates": sorted(candidates, key=lambda row: (row["separationSeconds"], row["visit"], row["version"]))}


def main(mode, output):
    assert mode in ("capture", "replay")
    plan = pinned(HERE / "protocollo.json", PLAN)
    previous = HERE.parent / "BKL046-DECam-controlli-indipendenti-v1/riscontro.json"
    catalogue = pinned(previous, plan["rCatalogueSha256"])
    items = []
    for field, visits in plan["rVisits"].items():
        for visit in visits:
            anchors = [row for row in catalogue["fields"][field]["candidatePairs"] if row["visit"] == visit]
            assert len(anchors) == 1
            items.append((field, visit, anchors[0]))
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(lambda item: find_pair(item, plan, mode == "capture"), items))
    result = {"schema": "BKL046_DECAM_EXTERNAL_CANDIDATES_RESULT_V1", "planSha256": PLAN, "rows": rows,
              "nativeStarted": False, "pixelsRead": False, "scientificClosures": 0}
    publish(Path(output), canonical(result))
    for row in rows:
        print(row["field"], row["rVisit"], row["rows"], len(row["gCandidates"]), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
