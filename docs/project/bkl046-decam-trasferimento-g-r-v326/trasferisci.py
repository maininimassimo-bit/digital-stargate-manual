"""Transfer a DECam instrumental color slope to an independent field."""
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT.parent / "BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np


def read(path, digest=None):
    raw = path.read_bytes()
    if digest and hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Digest mismatch: {path.name}")
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def color(star, estimator, radius):
    delta = star["delta"][estimator]
    value = delta["instrumentalMag5"]
    if radius != 5:
        g = star["estimators"]["g"][estimator][f"growth{radius}"]
        r = star["estimators"]["r"][estimator][f"growth{radius}"]
        value -= 2.5 * np.log10(g / r)
    return value


def input_arrays(pair, estimator, radius):
    stars = sorted(pair["stars"], key=lambda s: s["sourceId"])
    ids = [s["sourceId"] for s in stars]
    x = np.asarray([s["gaiaBpRp"] for s in stars], dtype=float)
    y = np.asarray([color(s, estimator, radius) for s in stars], dtype=float)
    if len(set(ids)) != len(ids) or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError(f"Incomplete or duplicated input: {pair['ccd']}")
    return ids, x, y


def training_slope(train_arrays):
    centered = [(x-x.mean(), y-y.mean()) for _, x, y in train_arrays]
    numerator = sum(x @ y for x, y in centered)
    denominator = sum(x @ x for x, _ in centered)
    return float(numerator / denominator)


def evaluate(x, y, slope, anchors):
    selection = np.zeros(len(x), dtype=bool)
    selection[list(anchors)] = True
    z = float(np.mean(y[selection] - slope*x[selection]))
    const = float(np.mean(y[selection]))
    indices = np.flatnonzero(~selection)
    predicted = slope*x[indices] + z
    errors = predicted-y[indices]
    baseline = const-y[indices]
    return dict(intercept=z, constant=const, indices=indices.tolist(),
                predictions=predicted.tolist(), errors=errors.tolist(),
                rmse=float(np.sqrt(np.mean(errors**2))),
                mae=float(np.mean(np.abs(errors))),
                maxAbsoluteError=float(np.max(np.abs(errors))),
                constantRmse=float(np.sqrt(np.mean(baseline**2))),
                constantMae=float(np.mean(np.abs(baseline))))


def main():
    plan, plan_digest = read(ROOT / "protocollo.json", sys.argv[1])
    parent = ROOT.parent / "BKL046-DECam-cromatico-g-r-v325" / "riscontro.json"
    data, _ = read(parent, plan["parentResultSha256"])
    train = [p for p in data["pairs"] if p["field"] == "NGC1291"]
    target, = [p for p in data["pairs"] if p["field"] == "NGC253"]
    fixed = "fixed-0"
    ids, _, _ = input_arrays(target, fixed, 5)
    keys = [hashlib.sha256(i.encode("ascii")).hexdigest() for i in ids]
    anchors = sorted(range(len(ids)), key=keys.__getitem__)[:5]
    train_ids = [set(s["sourceId"] for s in p["stars"]) for p in train]
    if len(ids) != 12 or len(train) != 3 or len(train_ids[0]) != 18:
        raise ValueError("Frozen cohort size differs")
    if any(v != train_ids[0] for v in train_ids) or train_ids[0].intersection(ids):
        raise ValueError("Cohort identity mismatch")
    variants = []
    sensitivity = None
    for estimator in [fixed, *plan["sensitivityEstimators"]]:
        for radius in plan["sensitivityApertures"]:
            arrays = [input_arrays(p, estimator, radius) for p in train]
            slope = training_slope(arrays)
            _, x, y = input_arrays(target, estimator, radius)
            result = evaluate(x, y, slope, anchors)
            result.update(estimator=estimator, radiusPixels=radius, slope=slope,
                          missingTrainVisitSlopes={p["ccd"]:training_slope(arrays[:i] + arrays[i+1:])
                                                   for i, p in enumerate(train)})
            valid_colors = np.concatenate([a[1] for a in arrays])
            result["holdoutOutsideTrainColorRange"] = [ids[i] for i in result["indices"]
                if not valid_colors.min() <= x[i] <= valid_colors.max()]
            variants.append(result)
            if estimator == fixed and radius == 5:
                splits = [evaluate(x,y,slope,a) for a in combinations(range(len(ids)), 5)]
                if len(splits) != 792:
                    raise ValueError("Split count differs")
                quantiles = [0,.05,.5,.95,1]
                sensitivity = dict(splits=len(splits), quantiles=quantiles,
                    rmse=np.quantile([s["rmse"] for s in splits], quantiles).tolist(),
                    constantRmse=np.quantile([s["constantRmse"] for s in splits], quantiles).tolist(),
                    improving=sum(s["rmse"] < s["constantRmse"] for s in splits))
    primary, = [v for v in variants if v["estimator"] == fixed and v["radiusPixels"] == 5]
    report = dict(schema="BKL046_TRANSFER_DECAM_GAIA_COLOR_RESULT_V1", planSha256=plan_digest,
                  trainingVisits=[p["r"] for p in train], trainingUniqueStars=18,
                  targetVisit=target["r"], targetStarIds=ids, anchorIds=[ids[i] for i in anchors],
                  testIds=[ids[i] for i in primary["indices"]], primary=primary,
                  sensitivityVariants=variants, allAnchorSplits=sensitivity,
                  scientificClosures=0, pixInsightStarted=False)
    raw = (json.dumps(report, indent=2, allow_nan=False, sort_keys=True) + "\n").encode()
    with Path(sys.argv[2]).open("xb") as output:
        output.write(raw)
    print(hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()

