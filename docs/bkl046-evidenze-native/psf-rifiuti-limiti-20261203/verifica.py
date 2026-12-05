"""Bound repeatability on the eligible cohort including pairs without a fit."""
import hashlib
import json
import math
from pathlib import Path
import sys


SOURCE_SHA256 = "7f094328aee738a929a1c208eb90eeab37fbe78c6b46ed6204bcd7f393ac8c7b"
RECEIPT_SHA256 = "694a5fd5d6de7e90b15fc440469027a9c72cb8a1a5201121e173c3750468cf70"


def load_pinned(path, pin):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError(f"Different input {path.name}")
    return json.loads(raw)


def relative_error(fit):
    value = fit["rateRatio90sOver5s"]
    if not (math.isfinite(value) and value > 0):
        raise ValueError("Invalid measured ratio")
    return abs(value - 1.0)


def compare(records, key, model, missing, previous):
    fixed = []
    adaptive = []
    for row in records:
        fits = row[key]
        selected = min(fits, key=lambda name: (max(fits[name]["chi2PerPixel"]), name))
        fixed.append(fits[model])
        adaptive.append(fits[selected])

    n = len(records) + missing
    bounds = []
    for limit in (0.02, 0.05, 0.10):
        fixed_pass = [relative_error(fit) <= limit for fit in fixed]
        adaptive_pass = [relative_error(fit) <= limit for fit in adaptive]
        delta = sum(adaptive_pass) - sum(fixed_pass)
        pairs = zip(fixed_pass, adaptive_pass, strict=True)
        pairs_gained = sum((not a) and b for a, b in pairs)
        bounds.append({
            "maxRelativeDeviation": limit,
            "fixedPassAmongMeasured": sum(fixed_pass),
            "adaptivePassAmongMeasured": sum(adaptive_pass),
            "measuredPairsGained": pairs_gained,
            "measuredPairsLost": pairs_gained - delta,
            "fixedCohortPassFractionBounds": [sum(fixed_pass) / n, (sum(fixed_pass) + missing) / n],
            "adaptiveCohortPassFractionBounds": [sum(adaptive_pass) / n, (sum(adaptive_pass) + missing) / n],
            "pairedCohortEffectBounds": [(delta - missing) / n, (delta + missing) / n],
        })

    rank = (9 * n + 9) // 10
    def p90_bounds(fits):
        errors = sorted(relative_error(fit) for fit in fits)
        return [
            0.0 if rank <= missing else errors[rank - missing - 1],
            errors[rank - 1] if rank <= len(errors) else None,
        ]
    measured_wins = sum(
        abs(math.log(b["rateRatio90sOver5s"])) < abs(math.log(a["rateRatio90sOver5s"]))
        for a, b in zip(fixed, adaptive, strict=True)
    )
    if measured_wins != previous["adaptiveLowerAbsError"]:
        raise ValueError("Previously reported comparisons differ")
    return {
        "thresholds": bounds,
        "p90CohortRelativeDeviationBounds": {
            "fixed": p90_bounds(fixed),
            "adaptive": p90_bounds(adaptive),
        },
    }


def main(source, receipt, output):
    cohort = load_pinned(source, SOURCE_SHA256)
    prior = load_pinned(receipt, RECEIPT_SHA256)
    records = cohort["records"]
    refusals = cohort["refusals"]
    missing = sum(refusals.values())
    if (len(records), missing) != (736, 247) or prior["heldoutRefusals"] != refusals:
        raise ValueError("Cohort or refusal totals differ")
    result = {
        "schema": "BKL046_PSF_REPEATABILITY_REFUSAL_BOUNDS_V1",
        "sourceSha256": SOURCE_SHA256,
        "priorSha256": RECEIPT_SHA256,
        "scope": "Previously selected odd-tile NGC 6341 candidate cohort",
        "measured": len(records),
        "refusals": refusals,
        "cohort": len(records) + missing,
        "missingDataAssumptions": "None. Conditional on the fixed candidate cohort. Null upper P90 means no finite bound.",
        "fixedModel": prior["fixedModel"],
        "modes": {
            mode: compare(records, key, prior["fixedModel"], missing, prior["heldout"][mode]["combined"])
            for mode, key in (("transfer", "transferred"), ("local", "localTraining"))
        },
        "newNativeRuns": 0,
        "scientificClosures": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
