import json
import math
import sys
from hashlib import sha256
from pathlib import Path
from statistics import mean

PIN = "cc7aba22640ecbd62bc0e984cc634a3e5758297866284e89c75e7da85b8456e3"
GD1, GRW1, GRW2 = "GD153/UVIS1", "GRW70/UVIS1", "GRW70/UVIS2"
MODES = ("filter002", "qe002", "both002")
X, Y = "F438W-F606W", "F606W-F814W"
RESIDUAL_PINS = {
    "GD153": "c08da38fbf87080791edbdf78b11b14f5255d63d917e4a42aafbc47c1c7b564d",
    "GRW70": "5d7dacaf43fedd3211f73e33cf285b2d0e07a54d74bbf4a0818eb160ce2bc51e",
}


def pinned(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected input: {path.name}")
    return json.loads(raw)


def coordinate_mean(vectors):
    return tuple(mean(axis) for axis in zip(*vectors, strict=True))


def response_shifts(reports):
    responses = {}
    for star, report in reports.items():
        colors = {}
        for row in report["rows"]:
            if row["radiusPx"] == 5 and row["color"] in (X, Y):
                key = star, row["chip"], row["visit"]
                group = colors.setdefault(key, {})
                if row["color"] in group:
                    raise ValueError(f"Duplicate color {key}")
                group[row["color"]] = row["epochResidualMmag"]
        for key, group in colors.items():
            responses[key] = {}
            for mode in MODES:
                x, y = (group[c][mode] - group[c]["official"] for c in (X, Y))
                responses[key][mode] = (x / math.sqrt(2), (x + 2 * y) / math.sqrt(6))
    return responses


def evaluate(cohorts, responses, training, test):
    if set(training) & set(test):
        raise ValueError("Training contains a held-out visit")
    estimate = coordinate_mean([
        coordinate_mean([row["apertureVectorMmag"] for row in cohorts[c][v]["dithers"]])
        for c, v in training
    ])
    evaluated = {}
    for cohort, visit in test:
        star, chip = cohort.split("/UVIS")
        record = cohorts[cohort][visit]
        observed = coordinate_mean([d["apertureVectorMmag"] for d in record["dithers"]])
        shifts = {
            mode: coordinate_mean([responses[star, int(chip), d["dither"]][mode] for d in record["dithers"]])
            for mode in MODES
        }
        predictions = {}
        for mode, shift in shifts.items():
            entry = record["variantMeans"][mode]
            base, actual = entry["delta5"], entry["delta10"]
            prediction = base + 2 * math.fsum(a * b for a, b in zip(estimate, shift, strict=True))
            predictions[mode] = dict(baseline=base, predicted=prediction, observed=actual,
                                     correctUnadjusted=(base < 0) == (actual < 0),
                                     correctAdjusted=(prediction < 0) == (actual < 0),
                                     unadjustedError=abs(base - actual),
                                     adjustedError=abs(prediction - actual))
        evaluated[visit] = dict(observedVector=observed, predictions=predictions,
                                vectorError=math.dist(observed, estimate), zeroVectorError=math.hypot(*observed))
    return dict(trainingVisits=training, transferredVectorMmag=estimate, results=evaluated)


def summarize(folds):
    records = [row for fold in folds for row in fold["results"].values()]
    by_variant = {}
    for mode in MODES:
        rows = [r["predictions"][mode] for r in records]
        by_variant[mode] = dict(
            correctUnadjusted=sum(r["correctUnadjusted"] for r in rows),
            correctAdjusted=sum(r["correctAdjusted"] for r in rows),
            meanUnadjustedError=mean(r["unadjustedError"] for r in rows),
            meanAdjustedError=mean(r["adjustedError"] for r in rows))
    return dict(heldOutVisits=len(records), vectorMeanError=mean(r["vectorError"] for r in records),
                zeroVectorMeanError=mean(r["zeroVectorError"] for r in records), byVariant=by_variant)


def run(report, gd, grw):
    if report["schema"] != "BKL046_WFC3_COLOR_APERTURE_PROJECTION_V1":
        raise ValueError("Unexpected projection input")
    if any(item["nativeExecutions"] or item["scientificClosures"] for item in (report, gd, grw)):
        raise ValueError("Unexpected input promotion")
    cohorts = report["cohorts"]
    if {k: len(v) for k, v in cohorts.items()} != {GD1: 2, GRW1: 2, GRW2: 6}:
        raise ValueError("Unexpected observation support")
    responses = response_shifts({"GD153": gd, "GRW70": grw})
    sets = {cohort: [(cohort, visit) for visit in sorted(visits)] for cohort, visits in cohorts.items()}
    contrast = {
        "GD153_to_GRW70_UVIS1": [(sets[GD1], sets[GRW1])],
        "GRW70_to_GD153_UVIS1": [(sets[GRW1], sets[GD1])],
        "GRW70_UVIS1_to_UVIS2": [(sets[GRW1], sets[GRW2])],
        "GRW70_UVIS2_to_UVIS1": [(sets[GRW2], sets[GRW1])],
        "GRW70_SAME_UVIS2_LEAVE_ONE_OUT": [
            ([candidate for candidate in sets[GRW2] if candidate != visit], [visit])
            for visit in sets[GRW2]
        ],
    }
    scenarios = {}
    for name, split in contrast.items():
        folds = [evaluate(cohorts, responses, train, test) for train, test in split]
        scenarios[name] = dict(folds=folds, summary=summarize(folds))
    return dict(schema="BKL046_WFC3_HELD_OUT_APERTURE_PROJECTION_V1", inputs=dict(projection=PIN, **RESIDUAL_PINS),
                scenarios=scenarios, scientificClosures=0, nativeExecutions=0)


if __name__ == "__main__":
    projection, gd, grw, out = map(Path, sys.argv[1:])
    report = run(pinned(projection, PIN), pinned(gd, RESIDUAL_PINS["GD153"]),
                 pinned(grw, RESIDUAL_PINS["GRW70"]))
    raw = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if out.exists():
        if out.read_bytes() != raw:
            raise ValueError("Replay differs")
    else:
        with out.open("xb") as writer:
            writer.write(raw)
    print(sha256(raw).hexdigest())
