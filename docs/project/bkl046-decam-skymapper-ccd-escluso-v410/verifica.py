from hashlib import sha256
import json
from math import isclose, isfinite, sqrt
from pathlib import Path
from statistics import median
import sys


HERE = Path(__file__).parent
PLAN = "21ad173e0f237ecea987edd31b002899df668984b42efb88a2bf417aec085dba"
INPUTS = {"NGC1365": "BKL046-DECam-NGC1365-SkyMapper-v405",
          "NGC5128": "BKL046-DECam-NGC5128-geometria-v409"}
BANDS = ("g", "r", "pairedColor")
CCDS = ("N4", "N12", "S4", "S12")
MODELS = ("gOnly", "bothBands")


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(data)


def rms(values):
    return sqrt(sum(value * value for value in values) / len(values))


def metrics(sample):
    return {band: rms([star[band] for star in sample.values()]) for band in BANDS}


def read_visits(field, source):
    stars = source["stars"]
    expected = 122 if field == "NGC1365" else 570
    assert len(stars) == expected
    assert {row["ccd"] for row in stars.values()} == set(CCDS)
    assert not source["nativeStarted"] and source["scientificClosures"] == 0
    if field == "NGC1365":
        visits = [(item["exposures"], item["rawRms"]) for item in source["rows"]]
        assert len(visits) == 3 and all(len(star["measurements"]) == 3 for star in stars.values())
        getter = lambda star, i: {band: star["measurements"][i][band]["raw"] for band in ("g", "r")}
    else:
        visits = [({band: source["inputs"][band+"-sci"]["identity"]["EXPNUM"] for band in ("g", "r")},
                   source["summary"]["rawRms"])]
        getter = lambda star, i: star["raw"]
    for i, (exposures, reported) in enumerate(visits):
        values = {sid: getter(star, i) for sid, star in stars.items()}
        for s in values.values():
            assert all(isfinite(s[band]) for band in ("g", "r"))
        by_star = {sid: {**v, "pairedColor": v["g"] - v["r"]} for sid, v in values.items()}
        for band, observed in metrics(by_star).items():
            assert isclose(observed, reported[band], abs_tol=1e-12, rel_tol=0)
        yield exposures, {ccd: {sid: by_star[sid] for sid, star in stars.items() if star["ccd"] == ccd}
                          for ccd in CCDS}


def evaluate_fold(data, excluded):
    held = data[excluded]
    training_by_ccd = {ccd: stars for ccd, stars in data.items() if ccd != excluded}
    counts = {ccd: len(stars) for ccd, stars in training_by_ccd.items()}
    row = {"heldDetector": excluded, "testStars": len(held), "trainingStarsByCcd": counts}
    if len(held) < 3 or min(counts.values()) < 3:
        return {**row, "status": "INSUFFICIENT_SUPPORT"}
    train = {sid: star for group in training_by_ccd.values() for sid, star in group.items()}
    assert len(train) == sum(counts.values()) and not train.keys() & held.keys()
    raw = metrics(held)
    offsets = {band: median(star[band] for star in train.values()) for band in ("g", "r")}
    results = {}
    for model in MODELS:
        shift_g = offsets["g"]
        shift_r = 0 if model == "gOnly" else offsets["r"]
        corrected = {}
        for sid, star in held.items():
            g, r = star["g"] - shift_g, star["r"] - shift_r
            corrected[sid] = {"g": g, "r": r, "pairedColor": g - r}
        if model == "gOnly":
            assert all(corrected[sid]["r"] == star["r"] for sid, star in held.items())
        fitted = metrics(corrected)
        g_color = all(fitted[band] < raw[band] for band in ("g", "pairedColor"))
        r_requirement = fitted["r"] == raw["r"] if model == "gOnly" else fitted["r"] < raw["r"]
        results[model] = {"adjustedRms": fitted, "passes": g_color and r_requirement,
                          "degradedBands": [band for band in BANDS if fitted[band] > raw[band]]}
    return {**row, "status": "DESCRIPTIVE", "rawRms": raw, "trainedOffsets": offsets, "models": results}


def main(destination):
    plan = checked(HERE / "protocollo.json", PLAN)
    report = []
    for field, folder in INPUTS.items():
        source = checked(HERE.parent / folder / "riscontro.json", plan["inputHashes"][field])
        for exposures, data in read_visits(field, source):
            folds = [evaluate_fold(data, ccd) for ccd in CCDS]
            passed = {model: sum(row.get("models", {}).get(model, {}).get("passes", False)
                                 for row in folds) for model in MODELS}
            report.append({"field": field, "exposures": exposures, "folds": folds, "foldsPassed": passed})
    summary = {model: sum(row["foldsPassed"][model] for row in report) for model in MODELS}
    total = sum(len(row["folds"]) for row in report)
    result = {"schema": "BKL046_DECAM_HELD_CCD_CALIBRATION_RESULT_V1", "planSha256": PLAN, "visits": report,
              "foldsPassed": summary, "totalFolds": total, "scientificClosures": 0, "nativeStarted": False,
              "allFoldsPassed": {model: count == total for model, count in summary.items()}}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
