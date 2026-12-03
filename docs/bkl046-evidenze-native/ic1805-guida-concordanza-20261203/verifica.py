"""Reconcile guide diagnostics and repair outcomes within observed IC1805 regions."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median


PINS = {
    "holdout": "96ed28df67ef7dcd45eb7d1f912a01d912379ce07d3523c18b0589ff923db041",
    "outcomes": "7756efe3a37877103207439a52853c6a39f0cbcedf1c809ac3e4c1c9f7319fd9",
}
MEASURES = ("clippedRmsRelativeToSpan", "boundaryGradientRmsRelativeToSpan")
METHODS = ("hard", "featherOne")
THRESHOLD = 0.30


def load(path, role):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[role]:
        raise ValueError(f"Unverified {role}")
    return json.loads(raw)


def key(row):
    return (tuple(row["originYX"]), row["targetEpoch"], row["capQuantile"], row["guideShiftBinnedPixels"])


def concordance(rows):
    improving = [r["guideHoldoutRms"] for r in rows if r["improved"] and r["guideHoldoutRms"] is not None]
    declining = [r["guideHoldoutRms"] for r in rows if not r["improved"] and r["guideHoldoutRms"] is not None]
    pair_count = len(improving) * len(declining)
    if not pair_count:
        return {"pairs": 0, "probabilityLowerErrorOnImprovement": None}
    points = sum(1 if a < b else 0.5 if a == b else 0 for a in improving for b in declining)
    return {"pairs": pair_count, "probabilityLowerErrorOnImprovement": points / pair_count}


def metrics(rows):
    accepted = [r for r in rows if r["guideHoldoutRms"] is not None and r["guideHoldoutRms"] <= THRESHOLD]
    accepted_improvement = sum(r["improved"] for r in accepted)
    return {
        "cases": len(rows), "jointImprovementsWithoutGate": sum(r["improved"] for r in rows),
        "accepted": len(accepted), "acceptedImprovements": accepted_improvement,
        "acceptedNonImprovements": len(accepted) - accepted_improvement,
        "medianRepairToClippedRatio": {k: median(r["ratios"][k] for r in rows) for k in MEASURES},
        "discrimination": concordance(rows),
    }


def analyze(diagnostic, outcomes):
    holdout = {key(row): row for row in diagnostic["cases"]}
    measures = {key(row): row for row in outcomes["rows"]}
    if len(holdout) != len(measures) or holdout.keys() != measures.keys() or len(holdout) != 96:
        raise ValueError("Outcomes and observed holdout keys differ")
    answer = {}
    for method in METHODS:
        rows = []
        for case in sorted(holdout):
            diag = holdout[case]
            row = measures[case]["methods"]
            ratios = {name: row[method][name] / row["clippedOnly"][name] for name in MEASURES}
            improve = all(value < 1 for value in ratios.values())
            if method == "hard" and improve != diag["jointImprovement"]:
                raise ValueError("Archived hard repair outcome differs")
            rows.append({"location": case[0], "direction": case[1], "cap": case[2], "shift": case[3],
                         "ratios": ratios, "improved": improve, "guideHoldoutRms": diag["guideHoldoutRms"]})
        locations = sorted({row["location"] for row in rows})
        groups = [metrics([r for r in rows if r["location"] == location]) for location in locations]
        comparable = [group["discrimination"]["probabilityLowerErrorOnImprovement"] for group in groups
                      if group["discrimination"]["pairs"]]
        if not comparable:
            raise ValueError("No regions contain both outcomes")
        omit_one = [metrics([r for r in rows if r["location"] != location])["discrimination"]
                    ["probabilityLowerErrorOnImprovement"] for location in locations]
        answer[method] = {"all": metrics(rows), "zeroAdditionalShift": metrics([r for r in rows if r["shift"] == 0]),
                          "regions": [{"originYX": location, **group} for location, group in zip(locations, groups)],
                          "regionsWithComparableOutcomes": len(comparable),
                          "macroAreaDiscrimination": sum(comparable) / len(comparable),
                          "pooledDiscriminationRemoveOneRegionRange": [min(omit_one), max(omit_one)]}
    return {"schema": "BKL046_IC1805_INDEPENDENT_CLIP_GUIDE_AREA_CONCORDANCE_V1",
            "inputPins": PINS, "holdoutThreshold": THRESHOLD, "physicalTilingUnits": 8, "results": answer,
            "thresholdQualified": False, "nativeRun": False, "scientificClosures": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("holdout", "outcomes", "output"):
        parser.add_argument(label, type=Path)
    args = parser.parse_args()
    report = analyze(load(args.holdout, "holdout"), load(args.outcomes, "outcomes"))
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
