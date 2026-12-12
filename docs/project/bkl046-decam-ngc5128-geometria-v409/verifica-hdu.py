from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import asin, cos, degrees, isfinite, radians, sin, sqrt
from pathlib import Path
import sys


HERE = Path(__file__).parent
PLAN = "6d8c08739db6bba68bd66a632d29bbaa503db5f6e37edd4283942ce0ae1eb31f"
GEOMETRY = ("CCDNUM", "NAXIS1", "NAXIS2")


def require_bytes(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def main():
    assert Path(sys.argv[1]).resolve() == HERE and sys.argv[2] in ("capture", "replay")
    plan = json.loads(require_bytes(HERE / "protocollo.json", PLAN))
    results = json.loads(require_bytes(HERE.parent / "BKL046-DECam-quarto-campo-v407/riscontro.json", plan["searchResultSha256"]))
    field = plan["field"]
    assert field == results["selectedField"]
    candidates = []
    for r in results["rows"]:
        if r["field"] != field:
            continue
        r_source = r["r"]["sci"]
        for g in r["gCandidates"]:
            g_source = g["sci"]
            if g["separationSeconds"] > 600 or r["rVisit"][4:10] != g["visit"][4:10]:
                continue
            if (r_source["exposure"], r_source["proposal"]) != (g_source["exposure"], g_source["proposal"]):
                continue
            dr = radians(g_source["ra_center"] - r_source["ra_center"])
            dd = radians(g_source["dec_center"] - r_source["dec_center"])
            b1, b2 = (radians(item["dec_center"]) for item in (r_source, g_source))
            angle = degrees(2 * asin(sqrt(sin(dd / 2)**2 + cos(b1) * cos(b2) * sin(dr / 2)**2)))
            pair = {"rVisit": r["rVisit"], "gVisit": g["visit"], "gVersion": g["version"],
                    "exptime": g_source["exposure"], "programme": g_source["proposal"],
                    "separationSeconds": g["separationSeconds"], "pointingDegrees": angle}
            candidates.append((pair, r, g))
    candidates.sort(key=lambda item: tuple(item[0][key] for key in
                    ("pointingDegrees", "separationSeconds", "rVisit", "gVisit", "gVersion")))
    pair, r, g = candidates[0]
    assert pair["pointingDegrees"] <= .1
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
              "indexed": usable, "exactG": g, "exactR": r["r"], "rankedCandidates": [item[0] for item in candidates],
              "sources": {band: {kind: readings[band, kind][1] for kind in ("sci", "dq")} for band in ("g", "r")},
              "detectorCriterionSatisfied": usable.keys() == set(plan["detectors"]),
              "pixelsRead": False, "nativeStarted": False, "scientificClosures": 0}
    lib["save"](sys.argv[3], lib["jsonbytes"](result))
    print(field, pair["gVisit"], pair["rVisit"], sorted(usable), flush=True)


if __name__ == "__main__":
    main()
