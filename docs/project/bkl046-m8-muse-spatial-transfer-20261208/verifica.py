"""Hold out contiguous blocks when comparing MUSE overlap scale and background."""
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
from statistics import median, mean
import sys

POLICY_SHA256 = "fd582ec7584498569905303f66cdee8f387e9aa19a7c6b6f86028c47eb0f9898"
METRIC_INDEX = {"Halpha": 0, "NB659MeasuredBand": 3, "NB659Lines": 5}


def load(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return json.loads(raw.decode("utf-8-sig"))


def fit(model, training):
    x, y = zip(*training, strict=True)
    if model == "identity":
        return 1.0, 0.0
    if model == "offset":
        return 1.0, mean(y) - mean(x)
    prior_x, prior_y = (mean(x), mean(y)) if model == "positiveAffine" else (0.0, 0.0)
    denom = sum((value - prior_x) ** 2 for value in x)
    if denom <= 0:
        return None
    gain = sum((a - prior_x) * (b - prior_y) for a, b in training) / denom
    return (gain, prior_y - gain * prior_x) if gain > 0 else None


def run_models(training, held, models):
    target = [y for _, y in held]
    scale = math.sqrt(mean(y * y for y in target))
    robust_scale = median(abs(y) for y in target)
    outcomes = {}
    for model in models:
        parameters = fit(model, training)
        if parameters is None:
            outcomes[model] = dict(status="REJECT_NONPOSITIVE_OR_RANK")
            continue
        gain, offset = parameters
        predicted = [gain * x + offset for x, _ in held]
        residuals = [fitted - y for fitted, y in zip(predicted, target, strict=True)]
        outcomes[model] = dict(status="EVALUATED", gain=gain, offset=offset,
                               nrmse=math.sqrt(mean(e ** 2 for e in residuals)) / scale if scale else None,
                               nmae=mean(abs(e) for e in residuals) / robust_scale if robust_scale else None,
                               sameSign=sum((a > 0 and b > 0) or (a < 0 and b < 0)
                                            for a, b in zip(predicted, target, strict=True)))
    return outcomes


def distance(a, b):
    return max(abs(p - q) for p, q in zip(a["cell"], b["cell"], strict=True))


def line_groups(rows, axis, direction):
    split = median(row["cell"][axis] for row in rows) if rows else 0
    lower = [row for row in rows if row["cell"][axis] < split]
    upper = [row for row in rows if row["cell"][axis] > split]
    training, held = (lower, upper) if direction == "lower" else (upper, lower)
    guarded = [row for row in training if all(distance(row, other) > 1 for other in held)]
    assert all(distance(a, b) > 1 for a, b in product(guarded, held))
    return guarded, held, split, len(training) - len(guarded), len(rows) - len(lower) - len(upper)


def paired_values(rows, metric):
    index = METRIC_INDEX[metric]
    return [(row["left"][index], row["right"][index]) for row in rows]


def compare(pair, policy):
    grids = []
    for grid in pair["grids"]:
        rows = grid["rows"]
        assert len({tuple(row["cell"]) for row in rows}) == len(rows)
        folds = []
        for axis_name, direction in product(policy["axis"], policy["trainingDirections"]):
            axis = "xy".index(axis_name)
            training, held, cut, guarded, central = line_groups(rows, axis, direction)
            eligible = len(training) >= policy["trainingMinimumBlocks"] and len(held) >= policy["testMinimumBlocks"]
            case = dict(axis=axis_name, trainingDirection=direction, cutCell=cut, blockedTraining=guarded,
                        excludedCenter=central, training=[row["cell"] for row in training],
                        held=[row["cell"] for row in held], status="EVALUATED" if eligible else "INSUFFICIENT_SUPPORT")
            if eligible:
                case["metrics"] = {metric: run_models(paired_values(training, metric),
                                                      paired_values(held, metric), policy["models"])
                                   for metric in policy["eligibleEndpoints"]}
            folds.append(case)
        grids.append(dict(phaseArcsec=grid["phaseArcsec"], originalBlocks=len(rows), folds=folds))
    return dict(left=pair["left"], right=pair["right"], grids=grids)


def main(source, output):
    policy = load(Path(__file__).with_name("protocollo.json"), POLICY_SHA256)
    archived = load(source, policy["overlapSha256"])
    assert archived["schema"] == "BKL046_M8_MUSE_COMMON_SKY_RESULT_V1" and len(archived["pairs"]) == 3
    assert fit("positiveAffine", [(1.0, 6.0), (2.0, 9.0), (3.0, 12.0)]) == (3.0, 3.0)
    assert fit("positiveGain", [(1.0, -2.0), (2.0, -4.0)]) is None
    assert fit("positiveAffine", [(1.0, 2.0), (1.0, 3.0)]) is None
    pairs = [compare(row, policy) for row in archived["pairs"]]
    report = dict(schema="BKL046_M8_MUSE_SPATIAL_TRANSFER_V1", protocolSha256=POLICY_SHA256,
                  overlapSha256=policy["overlapSha256"], pairs=pairs, signedMeasurementsRetained=True,
                  originalPointings=3, newPointings=0, absoluteCalibrationAccepted=False,
                  scientificClosures=0, nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))