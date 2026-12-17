from hashlib import sha256
from itertools import combinations
import json
from math import isclose, sqrt
from pathlib import Path
from statistics import mean
import sys


HERE = Path(__file__).parent
PLAN = "d78da98227ec8770aebdd75b3403542b265c91a521b01924e736fd84f1037232"
BANDS = ("g", "r", "pairedColor")
CCDS = ("N4", "N12", "S4", "S12")
MODELS = ("raw", "NGC1291 rate", "NGC253 rate")


def load(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return json.loads(data)


def within_tolerance(observed, expected):
    assert isclose(observed, expected, abs_tol=1e-12, rel_tol=0), (observed, expected)


def decompose(values):
    flat = [value for part in values.values() for value in part]
    overall = mean(flat)
    mse = mean(value**2 for value in flat)
    center = mean((value - overall)**2 for value in flat)
    chips = {ccd: {"n": len(items), "mean": mean(items)} for ccd, items in values.items()}
    for ccd, items in values.items():
        chips[ccd]["centeredRms"] = sqrt(mean((value - chips[ccd]["mean"])**2 for value in items))
    between = sum(row["n"] * (row["mean"] - overall)**2 for row in chips.values()) / len(flat)
    within = sum(row["n"] * row["centeredRms"]**2 for row in chips.values()) / len(flat)
    within_tolerance(center, between + within)
    within_tolerance(mse, overall**2 + between + within)
    return {"rms": sqrt(mse), "mean": overall, "centeredRms": sqrt(center),
            "mseTerms": {"squaredMean": overall**2, "betweenCcd": between, "withinCcd": within},
            "measurementsByCcd": chips}


def residual(star, visit, model, band):
    pair = star["measurements"][visit]

    def magnitude(label):
        record = pair[label]
        return record["raw"] if model == "raw" else record["raw"] - record["transfer"][model.split()[0]]["rate"]

    return magnitude("g") - magnitude("r") if band == "pairedColor" else magnitude(band)


def grouped(stars, measurement):
    return {ccd: [measurement(star) for star in stars.values() if star["ccd"] == ccd] for ccd in CCDS}


def main(destination):
    plan = load(HERE / "protocollo.json", PLAN)
    source = load(HERE.parent / "BKL046-DECam-NGC1365-SkyMapper-v405/riscontro.json", plan["photometrySha256"])
    stars = source["stars"]
    assert len(stars) == 122 and len(source["rows"]) == 3
    assert {s["ccd"] for s in stars.values()} == set(CCDS)
    assert all(len(s["measurements"]) == 3 for s in stars.values())
    assert all(plan["models"] == list(MODELS) and row["measuredAllVisits"] ==
               sum(s["ccd"] == ccd for s in stars.values()) for ccd, row in source["cohorts"].items())
    visits = []
    for i, original in enumerate(source["rows"]):
        models = {}
        for model in MODELS:
            baseline = original["rawRms"] if model == "raw" else original["transferRms"][model.split()[0]]["rate"]
            models[model] = {}
            for band in BANDS:
                result = decompose(grouped(stars, lambda star: residual(star, i, model, band)))
                within_tolerance(result["rms"], baseline[band])
                models[model][band] = result
        visits.append({"exposures": original["exposures"], "models": models})

    intervisit = []
    for first, second in combinations(range(len(visits)), 2):
        metrics = {}
        for model in MODELS:
            metrics[model] = {band: decompose(grouped(stars, lambda star: residual(star, second, model, band) -
                                                      residual(star, first, model, band)))
                              for band in BANDS}
        intervisit.append({"gExposures": [visits[first]["exposures"]["g"], visits[second]["exposures"]["g"]],
                           "secondMinusFirst": metrics})

    result = {"schema": "BKL046_NGC1365_CCD_RESIDUALS_RESULT_V1", "planSha256": PLAN,
              "nativeStarted": False, "scientificClosures": 0, "visits": visits, "intervisit": intervisit}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
