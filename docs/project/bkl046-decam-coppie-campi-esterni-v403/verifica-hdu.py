from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).parent
PREVIOUS = HERE.parent / "BKL046-DECam-controlli-indipendenti-v1"
HDU_CODE = "ff150e55365866c63fe3c3bccaa87616d07bdb442dfa30a8e8c8e5cfe0bb1b86"
HDU_R = "b79690a6bd8dd0b4bb866884283bb2deb00fcae9d2cf32cbb6b290f89df11fc3"
SEARCH = "f0a020f2c13d1a461ad9f8bc2c6648b9982d32218aa68b96350cbce1184df09f"
CCD = ("N4", "N12", "S4", "S12")
GEOMETRY = ("CCDNUM", "NAXIS1", "NAXIS2")


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return data


def main():
    # The pinned legacy parser takes the evidence folder and mode from argv.
    source = PREVIOUS / "scegli-hdu.py"
    data = checked(source, HDU_CODE).decode()
    parts = data.split("raw=(OUT/'riscontro.json').read_bytes()")
    assert len(parts) == 2 and sys.argv[2] in ("capture", "replay")
    assert Path(sys.argv[1]).resolve() == HERE
    functions = {"__file__": str(source), "__name__": "hdu_parser"}
    exec(compile(parts[0], str(source), "exec"), functions)
    catalogue = json.loads(checked(HERE / "riscontro.json", SEARCH))
    reference = json.loads(checked(PREVIOUS / "piano-hdu.json", HDU_R))
    prior_r = {row["visit"]: row for row in reference["records"] if row["field"] == "NGC1365"}
    assert len(prior_r) == 3
    selected = []
    for row in catalogue["rows"]:
        if row["field"] != "NGC1365":
            continue
        r = prior_r[row["rVisit"]]
        assert row["r"] == r["products"]
        candidates = sorted(row["gCandidates"], key=lambda g: (g["separationSeconds"], g["visit"]))
        assert len(candidates) >= 1
        g = candidates[0]
        if len(candidates) > 1:
            assert g["separationSeconds"] < candidates[1]["separationSeconds"]
        assert g["sci"]["exposure"] == r["products"]["sci"]["exposure"] == 55
        selected.append((r, g))
    assert len(selected) == 3 and len({g["visit"] for _, g in selected}) == 3

    def inspect(pair):
        r, g = pair
        hdu, fields, wcs = (functions[name] for name in ("hdu", "FIELDS", "WCS"))
        sci, sci_pin = hdu(g["visit"], g["sci"], fields + wcs)
        dq, dq_pin = hdu(g["visit"], g["dq"], fields)
        qualified = {}
        for ccd in CCD:
            if ccd not in sci or ccd not in dq or ccd not in r["qualified"]:
                continue
            geometry = tuple(sci[ccd][key] for key in GEOMETRY)
            other = r["qualified"][ccd]
            if any(tuple(item[key] for key in GEOMETRY) != geometry
                   for item in (dq[ccd], other["sci"], other["dq"])):
                continue
            if any(sci[ccd].get(col.removeprefix("hdu:")) is None for col in wcs):
                continue
            qualified[ccd] = {"g": {"sci": sci[ccd], "dq": dq[ccd]}, "r": other}
        return {"rVisit": r["visit"], "gVisit": g["visit"], "gProducts": g,
                "separationSeconds": g["separationSeconds"], "qualifiedDetectorMetadata": qualified,
                "sourcePins": {"gSci": sci_pin, "gDq": dq_pin, "r": r["sourcePins"]}}

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(inspect, selected))
    result = {"schema": "BKL046_NGC1365_EXTERNAL_PAIR_HDU_RESULT_V1", "discoverySha256": SEARCH,
              "indexedRSha256": HDU_R, "requestedDetectors": CCD, "rows": rows,
              "pixelsRead": False, "nativeStarted": False, "scientificClosures": 0}
    functions["save"](sys.argv[3], functions["jsonbytes"](result))
    for row in rows:
        print(row["rVisit"], row["gVisit"], len(row["qualifiedDetectorMetadata"]), flush=True)


if __name__ == "__main__":
    main()
