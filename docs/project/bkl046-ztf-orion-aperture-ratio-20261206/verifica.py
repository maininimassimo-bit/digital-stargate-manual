"""Compare relative encircled flux on the frozen Orion held-out support."""
from hashlib import sha256
import json
from math import isclose, isfinite, log10
from pathlib import Path
from statistics import median
import sys

PINS = {
    "nights": "9a8328322bfe1db17a3a8766b88b96d2b2d4a0d9d7371a09b0180bc3f5df6486",
    "joint": "3014ba53f1a0f208825c6c697f52838ae0bf3ddd09c84fbcfea8767029a289de",
    "photometry": "3e3bfb99473ad30aa86118fcaa3e6c8447e39518cbf49592b9f984657449362e",
}
RECIPES = ("unconvolved", "header", "trainingMoments")


def read_pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[key]:
        raise ValueError(f"Pin differs for {key}")
    return raw


def p90(values):
    data = sorted(values)
    position = (len(data) - 1) * 0.9
    low = int(position)
    return data[low] + (data[min(low + 1, len(data) - 1)] - data[low]) * (position - low)


def aperture_mmag(ratios):
    small, large = ratios["3"], ratios["7"]
    if not all(isfinite(x) and x > 0 for x in (small, large)):
        raise ValueError("Nonpositive or nonfinite paired flux ratio")
    return -2500 * (log10(small) - log10(large))


def comparison_stats(rows, matches):
    values = {recipe: {sid: aperture_mmag(rows[sid]["ratios"][i]) for sid in matches}
              for i, recipe in enumerate(RECIPES)}
    summary = {}
    for recipe, by_star in values.items():
        errors = list(by_star.values())
        summary[recipe] = {
            "signedMedianMmag": median(errors),
            "absoluteMedianMmag": median(map(abs, errors)),
            "absoluteP90Mmag": p90(map(abs, errors)),
        }

    empirical = values["trainingMoments"]
    saved_wins = {}
    for control in RECIPES[:2]:
        baseline = values[control]
        deltas = [abs(empirical[sid]) - abs(baseline[sid]) for sid in matches]
        wins = {sid for sid, delta in zip(matches, deltas, strict=True) if delta < 0}
        saved_wins[control] = wins
        summary[control]["empiricalComparison"] = {
            "absoluteP90DeltaMmag": summary["trainingMoments"]["absoluteP90Mmag"]
                                    - summary[control]["absoluteP90Mmag"],
            "medianPairedAbsoluteDeltaMmag": median(deltas),
            "starsLowerAbsoluteContrast": len(wins),
            "starsEqualAbsoluteContrast": sum(delta == 0 for delta in deltas),
            "starsHigherAbsoluteContrast": sum(delta > 0 for delta in deltas),
        }
    return summary, saved_wins


def main(nights_path, joint_path, photometry_path, output):
    source = json.loads(read_pinned(nights_path, "nights"))
    previous = json.loads(read_pinned(joint_path, "joint"))
    photometry = read_pinned(photometry_path, "photometry")
    if (previous["sourceSha256"] != PINS["nights"] or source["nativePixInsightExecution"]
            or b'p["treatedDn"]/p["referenceDn"]' not in photometry):
        raise ValueError("Input roles or aperture-ratio convention differs")
    if not isclose(aperture_mmag({"3": 2.4, "7": 2.5}), aperture_mmag({"3": 9.6, "7": 10}),
                   rel_tol=0, abs_tol=1e-10):
        raise ValueError("Common-gain invariance failed")

    [field] = [row for row in source["fields"] if row["field"] == "Orion"]
    pairs = field["pairs"]
    folds = []
    for frozen in previous["folds"]:
        group = frozen["trainingGroup"]
        matches = frozen["heldOutIds"]
        pair_stats, wins = [], []
        for pair in pairs:
            [fold] = [item for item in pair["comparison"]["folds"] if item["trainingGroup"] == group]
            values = {row["id"]: row for row in fold["test"]}
            if len(values) != len(fold["test"]):
                raise ValueError("Duplicate held-out identifiers")
            pair_stats.append((pair["referenceIds"], values))
        if (len(pair_stats) != 2 or sorted(pair_stats[0][1].keys() & pair_stats[1][1].keys()) != matches
                or len(matches) != frozen["stars"]):
            raise ValueError("Common held-out roster differs")
        contrasts = []
        for exposures, values in pair_stats:
            summary, win_sets = comparison_stats(values, matches)
            contrasts.append({"exposures": exposures, "summary": summary})
            wins.append(win_sets)
        both_pairs = {control: len(wins[0][control] & wins[1][control]) for control in RECIPES[:2]}
        folds.append({"trainingGroup": group, "commonHeldoutStars": len(matches),
                      "pairs": contrasts, "starsWithLowerAbsoluteContrastInBothPairs": both_pairs})
    result = {
        "schema": "BKL046_ZTF_ORION_APERTURE_RATIO_HELDOUT_V1",
        "sourceSha256": PINS,
        "quantity": "-2500 log10[(F_treated(3)/F_reference(3))/(F_treated(7)/F_reference(7))]",
        "unit": "mmag",
        "aperturesPixels": [3, 7],
        "usesFittedFluxNormalization": False,
        "commonMultiplicativeGainCancels": True,
        "folds": folds,
        "nativePixInsightExecution": False,
        "scientificAcceptanceThresholdsEstablished": False,
        "scientificClosures": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))

