from hashlib import sha256
import json
from math import isclose, isfinite, sqrt
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).parent
PLAN_PIN = "dc25abe925b26c04dbd14554dbf489975e686ed0856673b97695ea990fdc8fb5"
BANDS = ("g", "r")


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(data)


def metric(residuals):
    return {"median": median(residuals),
            "rms": sqrt(sum(value * value for value in residuals) / len(residuals))}


def transfer(target_raw, donors, minimum):
    if len(donors) < minimum:
        return {"status": "INSUFFICIENT_DONORS", "available": sorted(donors), "required": minimum}
    fitted = {band: median(value[band] for value in donors.values()) for band in BANDS}
    shifts = {**fitted, "pairedColor": fitted["g"] - fitted["r"]}
    results = {}
    for band, shift in shifts.items():
        raw = [star[band] for star in target_raw.values()]
        baseline = metric(raw)
        adjusted = metric([value - shift for value in raw])
        results[band] = {"raw": baseline, "adjusted": adjusted,
                         "deltaRms": adjusted["rms"] - baseline["rms"],
                         "improved": adjusted["rms"] < baseline["rms"]}
    return {"status": "DESCRIPTIVE", "donors": sorted(donors), "offsets": fitted, "metrics": results}


def main(destination):
    plan = checked(HERE / "protocollo.json", PLAN_PIN)
    data = checked(HERE.parent / "BKL046-DECam-SkyMapper-coorte-estesa-v400/riscontro.json",
                   plan["calibrationSha256"])
    targets = checked(HERE.parent / "BKL046-DECam-SkyMapper-doppia-banda-v392/riscontro.json",
                      plan["targetsSha256"])
    assert not data["nativeStarted"] and data["scientificClosures"] == 0
    test = {field["field"]: field["exposures"] for field in targets["fields"]}
    calibration = {}
    all_calibrators = set()
    all_targets = set()
    for field in data["fields"]:
        name = field["field"]
        assert name not in calibration and len(field["qualified"]) >= 3
        all_calibrators.update(field["qualified"])
        assert field["exposures"].keys() == test[name].keys()
        pairs = {}
        for exposure, row in field["exposures"].items():
            stars = row["calibrationSources"]
            held_out = test[name][exposure]["stars"]
            all_targets.update(held_out)
            assert row["status"] == "DESCRIPTIVE" and len(stars) == row["train"]
            assert stars.keys() == field["qualified"].keys() and len(held_out) == row["test"]
            assert all(isfinite(src[b]) for src in stars.values() for b in BANDS)
            assert all(isfinite(src[b]) for src in held_out.values() for b in (*BANDS, "pairedColor"))
            assert all(isclose(src["pairedColor"], src["g"] - src["r"], rel_tol=0, abs_tol=1e-12)
                       for src in held_out.values())
            pairs[exposure] = {band: median(src[band] for src in stars.values()) for band in BANDS}
            assert row["offsets"] == pairs[exposure]
        calibration[name] = pairs
    assert calibration.keys() == test.keys() == {"NGC1291", "NGC253"}
    assert all_calibrators.isdisjoint(all_targets)
    output = {"schema": "BKL046_DECAM_SKYMAPPER_TRANSFER_RESULT_V1", "planSha256": PLAN_PIN,
              "nativeStarted": False, "scientificClosures": 0, "rows": []}
    for name in sorted(calibration):
        alternate = next(field for field in calibration if field != name)
        for exposure in sorted(calibration[name]):
            target = test[name][exposure]
            donors = {eid: value for eid, value in calibration[name].items() if eid != exposure}
            output["rows"].append({"field": name, "gExposure": int(exposure),
                                   "rExposure": target["rExposure"], "heldOutStars": len(target["stars"]),
                                   "withinField": transfer(target["stars"], donors, 2), "otherField": alternate,
                                   "acrossFields": transfer(target["stars"], calibration[alternate], 1)})
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(output, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
