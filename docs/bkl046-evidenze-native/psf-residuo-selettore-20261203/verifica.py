"""Use the archived PSF fits to test fit-residual model selection across fields."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys


INPUTS = {
    "selezione.json": "6c815a33ea37508cc85ed57588f5998229e95479c8e41b24ceb1081b6fc08048",
    "verifica-campo.json": "7f094328aee738a929a1c208eb90eeab37fbe78c6b46ed6204bcd7f393ac8c7b",
    "riscontro.json": "926907987b9009af9a790977defbdd9710b53581413875ea161ac866a4e9096f",
}
MODELS = ("GaussianIntegrated", "GaussianPoint", "MoffatEllipticIntegrated",
          "MoffatIntegrated", "MoffatPoint")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_input(root, name):
    raw = (root / name).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == INPUTS[name], name)
    return json.loads(raw)


def quantile(values, q):
    ordered = sorted(values)
    lower, part = divmod(q * (len(ordered) - 1), 1)
    index = int(lower)
    return ordered[index] + part * (ordered[min(index + 1, len(ordered) - 1)] - ordered[index])


def fit_features(source, ratio_key):
    require(set(source) == set(MODELS), "Unexpected models")
    values = {}
    for model, result in source.items():
        residuals = tuple(result["chi2PerPixel"])
        ratio = result[ratio_key]
        require(len(residuals) == 2 and all(math.isfinite(x) and x >= 0 for x in residuals)
                and math.isfinite(ratio) and ratio > 0, "Invalid fit features")
        values[model] = (max(residuals), math.log(ratio))
    return values


def summarize(rows, fixed):
    pairs = []
    selected = Counter()
    for row in rows:
        model = min(MODELS, key=lambda item: (row[item][0], item))
        selected[model] += 1
        pairs.append((row[fixed][1], row[model][1]))
    def metrics(values):
        return {
            "medianSignedLog": statistics.median(values),
            "p90AbsLog": quantile([abs(value) for value in values], 0.9),
        }
    fixed_values, adaptive_values = zip(*pairs, strict=True)
    return {
        "count": len(rows),
        "fixed": metrics(fixed_values),
        "adaptive": metrics(adaptive_values),
        "adaptiveLowerAbsError": sum(abs(b) < abs(a) for a, b in pairs),
        "adaptiveHigherAbsError": sum(abs(b) > abs(a) for a, b in pairs),
        "sameAbsError": sum(abs(b) == abs(a) for a, b in pairs),
        "selectedModels": dict(selected),
    }


def evaluate(rows, fixed):
    groups = {chip: [fits for number, fits in rows if chip == number] for chip in (1, 2)}
    require(sum(len(group) for group in groups.values()) == len(rows), "Unexpected chip")
    return {
        "combined": summarize([fits for _, fits in rows], fixed),
        "byChip": {chip: summarize(group, fixed) for chip, group in groups.items()},
    }


def main(root, output):
    train = read_input(root, "selezione.json")["records"]
    heldout = read_input(root, "verifica-campo.json")
    previous = read_input(root, "riscontro.json")
    training = [(row["scienceExtver"], fit_features(row["measured"], "ratio40sBOverA"))
                for row in train]
    require(len(training) == 677 and len(heldout["records"]) == 736, "Sample size changed")
    scores = {
        model: statistics.mean(quantile([abs(fits[model][1]) for c, fits in training if c == chip], 0.9)
                               for chip in (1, 2))
        for model in MODELS
    }
    fixed = min(MODELS, key=lambda model: (scores[model], model))
    require(fixed == previous["selectedModel"], "Training baseline changed")
    holdout = {
        label: evaluate([(r["scienceExtver"], fit_features(r[key], "rateRatio90sOver5s"))
                         for r in heldout["records"]], fixed)
        for label, key in (("transfer", "transferred"), ("local", "localTraining"))
    }
    for mode, value in holdout.items():
        actual = value["combined"]["fixed"]["p90AbsLog"]
        expected = previous["selectedHeldOut"][mode]["p90AbsLog"]
        require(abs(actual - expected) < 1e-14, "Published endpoint differs")
    result = {
        "schema": "BKL046_PSF_FIT_RESIDUAL_SELECTOR_V1",
        "sourceSha256": INPUTS,
        "fixedModel": fixed,
        "adaptiveRule": "Minimum of the larger of the two per-exposure chi2PerPixel values",
        "tieRule": "Lexical model name",
        "trainingScores": scores,
        "training": evaluate(training, fixed),
        "heldout": holdout,
        "heldoutRefusals": heldout["refusals"],
        "newNativeRuns": 0,
        "scientificClosures": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
