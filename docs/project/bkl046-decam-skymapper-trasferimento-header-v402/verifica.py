from hashlib import sha256
import json
from math import isclose, sqrt
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).parent
PLAN_PIN = "9432d8cdfa9e4ded107d0be8f99feb1a1850f6f952addfbf2ab225ef28f0d90a"
BANDS = ("g", "r")


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(data)


def rms(values):
    return sqrt(sum(value * value for value in values) / len(values))


def compare(fold, stars, target, headers):
    if fold["status"] == "INSUFFICIENT_DONORS":
        return fold
    assert fold["status"] == "DESCRIPTIVE"
    donors = fold["donors"]
    assert donors and len(set(donors)) == len(donors) and target not in donors
    delta = {band: headers[target]["bands"][band]["MAGZERO"]
             - median(headers[donor]["bands"][band]["MAGZERO"] for donor in donors)
             for band in BANDS}
    transported = {band: fold["offsets"][band] + delta[band] for band in BANDS}
    shifts = {**transported, "pairedColor": transported["g"] - transported["r"]}
    old_shifts = {**fold["offsets"], "pairedColor": fold["offsets"]["g"] - fold["offsets"]["r"]}
    metrics = {}
    for band, shift in shifts.items():
        raw = [star[band] for star in stars.values()]
        before = rms(raw)
        transferred = rms([value - old_shifts[band] for value in raw])
        assert isclose(before, fold["metrics"][band]["raw"]["rms"], abs_tol=1e-12, rel_tol=0)
        assert isclose(transferred, fold["metrics"][band]["adjusted"]["rms"], abs_tol=1e-12, rel_tol=0)
        adjusted = rms([value - shift for value in raw])
        metrics[band] = {"rawRms": before, "transferRms": transferred, "headerTransferRms": adjusted,
                         "improvedFromRaw": adjusted < before, "improvedFromTransfer": adjusted < transferred}
    return {"status": "DESCRIPTIVE", "donors": donors, "headerDelta": delta,
            "predictedOffsets": transported, "metrics": metrics}


def main(destination):
    plan = checked(HERE / "protocollo.json", PLAN_PIN)
    root = HERE.parent
    source = checked(root / "BKL046-DECam-normalizzazione-v396/riscontro.json", plan["headersSha256"])
    target_data = checked(root / "BKL046-DECam-SkyMapper-doppia-banda-v392/riscontro.json", plan["targetsSha256"])
    folds = checked(root / "BKL046-DECam-SkyMapper-trasferimento-v401/riscontro.json", plan["transferSha256"])
    headers = {str(row["bands"]["g"]["EXPNUM"]): row for row in source["headers"]}
    targets = {field["field"]: field["exposures"] for field in target_data["fields"]}
    count = sum(len(exposures) for exposures in targets.values())
    assert len(headers) == len(source["headers"]) == len(folds["rows"]) == count
    assert {str(row["gExposure"]) for row in folds["rows"]} == headers.keys()
    assert all(row["bands"][band]["EXPTIME"] == 90 for row in headers.values() for band in BANDS)
    result = {"schema": "BKL046_DECAM_SKYMAPPER_HEADER_TRANSFER_RESULT_V1", "planSha256": PLAN_PIN,
              "nativeStarted": False, "scientificClosures": 0, "rows": []}
    for fold in folds["rows"]:
        field = fold["field"]
        target = str(fold["gExposure"])
        r_exposure = fold["rExposure"]
        sample = targets[field][target]
        assert field == headers[target]["field"]
        assert r_exposure == headers[target]["bands"]["r"]["EXPNUM"] == sample["rExposure"]
        assert len(sample["stars"]) == fold["heldOutStars"]
        for label in ("withinField", "acrossFields"):
            original = fold[label]
            expected_field = field if label == "withinField" else fold["otherField"]
            assert all(headers[donor]["field"] == expected_field for donor in original.get("donors", ()))
            result["rows"].append({"field": field, "gExposure": int(target), "rExposure": r_exposure,
                                   "mode": label, **compare(original, sample["stars"], target, headers)})
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
