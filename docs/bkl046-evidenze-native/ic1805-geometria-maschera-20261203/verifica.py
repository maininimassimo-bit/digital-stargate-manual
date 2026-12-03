"""Summarize geometry and clustered failure rates in the frozen IC1805 replay."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


PIN = "7c1cae3a90da7396574cb04fa48f8bb773558edd3989951a4ff0c898de65924d"
DIRECTIONS = ("forward", "reverse")
METHODS = ("offset", "plane")


def summarize(group, method):
    errors = defaultdict(list)
    pair_passes = 0
    values = []
    for trial in group:
        pair = [abs(trial[direction]["models"][method]["relativeFluxError"]) for direction in DIRECTIONS]
        pair_passes += max(pair) <= 0.05
        errors[trial["target"]].extend(pair)
        values.extend(pair)
    return {
        "pairPasses": pair_passes,
        "distinctTargets": len(errors),
        "targetsPassingAllReferencesAndDirections": sum(max(group) <= 0.05 for group in errors.values()),
        "medianAbsoluteRelativeFluxError": median(values),
        "maximumAbsoluteRelativeFluxError": max(values),
        "worstTarget": max(errors, key=lambda target: max(errors[target])),
    }


def analyze(raw):
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Frozen IC1805 report hash differs")
    inputs = json.loads(raw)
    outcomes = defaultdict(list)
    for trial in inputs["trials"]:
        outcomes[trial["profile"], trial["fraction"]].append(trial)
    assert len(outcomes) == len(inputs["masks"]) == 21
    results = []
    for mask in inputs["masks"]:
        key = (mask["profile"], mask["peakFraction"])
        group = outcomes[key]
        targets = {trial["target"] for trial in group}
        references = {trial["reference"] for trial in group}
        combinations = {(trial["reference"], trial["target"]) for trial in group}
        assert len(group) == len(combinations) == 72 and len(targets) == 24 and len(references) == 3
        assert {(r, t) for r in references for t in targets} == combinations
        assert {trial["state"] for trial in group} == {mask["state"]}
        support = min(min(fold["heldout"], fold["train"]) for fold in mask["foldSupport"])
        assert (support >= 6) == (mask["state"] == "EVALUABLE")
        scored = {method: summarize(group, method) for method in METHODS} if support >= 6 else {}
        results.append({
            "profile": key[0], "peakFraction": key[1],
            "cleanCells": mask["cleanCells"],
            "minimumTrainOrHeldOutCells": support,
            "state": mask["state"], "byMethod": scored,
        })
    eligible = [row for row in results if row["byMethod"]]
    refused = [row for row in results if not row["byMethod"]]
    assert len(eligible) == 7 and len(refused) == 14
    return {
        "schema": "BKL046_IC1805_DIFFUSE_MASK_GEOMETRY_GROUPED_V1",
        "sourceReportSha256": PIN, "rows": results,
        "targetFramesPerGeometry": 24, "referenceFramesPerGeometry": 3,
        "referenceTargetPairsPerGeometry": 72, "scoredGeometries": len(eligible),
        "refusedGeometries": len(refused),
        "refusedDespiteAtLeastSixCleanCellsGlobally": sum(row["cleanCells"] >= 6 for row in refused),
        "worstGeometryByMethod": {
            method: {key: row[key] for key in ("profile", "peakFraction", "byMethod")}
            for method in METHODS
            for row in [max(eligible, key=lambda x: x["byMethod"][method]["maximumAbsoluteRelativeFluxError"])]
        },
        "maskKnownByConstruction": True, "newNativeRuns": 0, "scientificClosures": 0,
    }


source, output = map(Path, sys.argv[1:])
report = analyze(source.read_bytes())
with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(report, stream, indent=2, allow_nan=False, sort_keys=True)
    stream.write("\n")

