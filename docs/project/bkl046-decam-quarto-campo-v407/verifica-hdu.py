from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys


HERE = Path(__file__).parent
PLAN = "969eba03e8a65ca1d3d12175b0a78ac6b79fa880b8631ad5b88089930c850701"
GEOMETRY = ("CCDNUM", "NAXIS1", "NAXIS2")


def require_bytes(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def main():
    assert Path(sys.argv[1]).resolve() == HERE and sys.argv[2] in ("capture", "replay")
    plan = json.loads(require_bytes(HERE / "protocollo-prova-g.json", PLAN))
    results = json.loads(require_bytes(HERE / "riscontro.json", plan["searchResultSha256"]))
    field = results["selectedField"]
    assert field == results["rank"][0]
    pair, = results["perFieldSelected"][field]
    r, = [row for row in results["rows"] if row["field"] == field and row["rVisit"] == pair["rVisit"]]
    g, = [row for row in r["gCandidates"] if (row["visit"], row["version"]) == (pair["gVisit"], pair["gVersion"])]
    source = HERE.parent / "BKL046-DECam-controlli-indipendenti-v1/scegli-hdu.py"
    parts = require_bytes(source, plan["hduParserSha256"]).decode().split("raw=(OUT/'riscontro.json').read_bytes()")
    assert len(parts) == 2
    lib = {"__file__": str(source), "__name__": "frozen_hdu_api"}
    exec(compile(parts[0], str(source), "exec"), lib)

    def query(job):
        band, record, kind = job
        columns = lib["FIELDS"] + (lib["WCS"] if kind == "sci" else [])
        indexed, metadata = lib["hdu"](record["visit"], record[kind], columns)
        return (band, kind), (indexed, metadata)

    with ThreadPoolExecutor(max_workers=2) as pool:
        readings = dict(pool.map(query, [(band, record, kind) for band, record in (("g", g), ("r", r["r"]))
                                         for kind in ("sci", "dq")]))
    usable = {}
    for ccd in plan["detectors"]:
        if not all(ccd in index for index, _ in readings.values()):
            continue
        records = {band: {kind: readings[band, kind][0][ccd] for kind in ("sci", "dq")}
                   for band in ("g", "r")}
        shapes = {tuple(image[key] for key in GEOMETRY) for items in records.values() for image in items.values()}
        valid_wcs = all(isinstance(rec["sci"].get(key[4:]), (int, float)) and isfinite(rec["sci"][key[4:]])
                        for rec in records.values() for key in lib["WCS"])
        if len(shapes) == 1 and valid_wcs:
            usable[ccd] = records
    result = {"schema": "BKL046_DECAM_G_ONLY_HDU_RESULT_V1", "planSha256": PLAN, "field": field, "pair": pair,
              "indexed": usable, "exactG": g, "exactR": r["r"],
              "sources": {band: {kind: readings[band, kind][1] for kind in ("sci", "dq")} for band in ("g", "r")},
              "detectorCriterionSatisfied": usable.keys() == set(plan["detectors"]),
              "pixelsRead": False, "nativeStarted": False, "scientificClosures": 0}
    lib["save"](sys.argv[3], lib["jsonbytes"](result))
    print(field, pair["gVisit"], pair["rVisit"], sorted(usable), flush=True)


if __name__ == "__main__":
    main()
