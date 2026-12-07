import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

SOURCE_SHA256 = "17bbe712f846c916b87bab7ac6a9fe738f24ffdd5646549e5e5b809d2c416724"
GRIDS = ("brightGrid", "darkGrid")
WEIGHTS = ("equal", "inverseInputVariance", "inverseOutputPixelVariance")
MODELS = ("fullSigma", "diagonalSigma")


def scale(values):
    center = statistics.median(values)
    result = 1.4826 * statistics.median(abs(value - center) for value in values)
    if not math.isfinite(result) or result <= 0:
        raise ValueError("Invalid blank scale")
    return result


def tails(values, factor):
    return {"positive": sum(v >= 5 * factor for v in values),
            "negative": sum(v <= -5 * factor for v in values)}


def analyze(pairs, grid, weight, model):
    samples = []
    for pair in pairs:
        rows = pair["routes"][grid][weight]["measurements"]
        if len(rows) != pair["commonPositions"]:
            raise ValueError("Position count changed")
        values = [row["flux"] / row[model] for row in rows]
        if not all(math.isfinite(value) for value in values):
            raise ValueError("Nonfinite standardized flux")
        samples.append(values)
    scales = [scale(values) for values in samples]
    folds = []
    for index, (pair, values, measured) in enumerate(zip(pairs, samples, scales, strict=True)):
        training = scales[:index] + scales[index + 1:]
        correction = statistics.median(training)
        folds.append(dict(bright=pair["bright"], dark=pair["dark"], positions=len(values),
                          measuredScale=measured, trainingCorrection=correction,
                          errorBefore=abs(math.log(measured)),
                          errorAfter=abs(math.log(measured / correction)),
                          tailsBefore=tails(values, 1), tailsAfter=tails(values, correction)))
    return dict(folds=folds, improved=sum(f["errorAfter"] < f["errorBefore"] for f in folds),
                medianErrorBefore=statistics.median(f["errorBefore"] for f in folds),
                medianErrorAfter=statistics.median(f["errorAfter"] for f in folds))


def main(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("Source digest mismatch")
    pairs = json.loads(raw)["pairs"]
    nights = [row[key][:8] for row in pairs for key in ("bright", "dark")]
    if len(pairs) != 5 or len(set(nights)) != 10 or sum(p["commonPositions"] for p in pairs) != 332:
        raise ValueError("Unexpected validation partition")
    routes = {grid: {weight: {model: analyze(pairs, grid, weight, model) for model in MODELS}
                     for weight in WEIGHTS} for grid in GRIDS}
    return dict(schema="BKL046_M20_WCS_BLANK_SCALE_HELD_OUT_PAIR_V1", sourceSha256=SOURCE_SHA256,
                distinctNights=10, commonPositions=332, routes=routes, nativeExecutions=0,
                scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), sort_keys=True, indent=2, allow_nan=False))