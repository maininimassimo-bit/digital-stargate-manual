"""Check all pairings and both imposed-level assignments on the pinned Orion cohort."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "d70f9423bb15fcb93b9fca49980997f8ef9470afe7e9fb6af887a29ff24e6939"
plan = json.loads(verified(root / "protocollo.json", authority))
archive, transfer, cygnus, previous, runtime, output = map(Path, sys.argv[1:])
driver = previous / "calibra.py"
source = verified(driver, plan["controllerSha256"]).decode("utf-8")
baseline = json.loads(verified(previous / "riscontro.json", plan["reportSha256"]))
env = {"__file__": str(driver)}
original_argv = sys.argv
try:
    sys.argv = [str(driver), *map(str, (archive, transfer, cygnus, runtime, output))]
    exec(compile(source[:source.index("\nobserved = detrend(levels)")], str(driver), "exec"), env)
finally:
    sys.argv = original_argv

np = env["np"]
original_detrend = env["detrend"]
env["detrend"] = lambda levels: levels  # Retrieve the original engine's substituted medians before detrending.
nights, plane, levels = (env[key] for key in ("nights", "plane", "levels"))
if len(levels) != baseline["cells"] or len(nights) != 4 or len(set(nights)) != 4:
    raise ValueError("Invalid inherited cohort")
matchings = plan["pairs"]
if len(matchings) != 3 or len({tuple(pair) for matching in matchings for pair in matching}) != 6:
    raise ValueError("Incomplete pairing roster")


def contrast(series, matching):
    residual = series - plane @ np.linalg.lstsq(plane, series, rcond=None)[0]
    direct = np.column_stack([series[:, j] - series[:, i] for i, j in matching])
    differenced = np.column_stack([residual[:, j] - residual[:, i] for i, j in matching])
    np.testing.assert_allclose(differenced, direct-plane @ np.linalg.lstsq(plane, direct, rcond=None)[0],
                               rtol=0, atol=1e-10)
    return differenced


def evaluate(residual):
    views = []
    for order in ((0, 1), (1, 0)):
        scores = env["prediction"](residual[:, order])
        held = scores[:, :, 2]
        views.append({"residualOrder": list(order), "scores": scores.tolist(),
                      "improvedHeldSectors": np.flatnonzero(held[1] < held[0]).tolist()})
    return views


records = []
for matching in matchings:
    if sorted(i for pair in matching for i in pair) != [0,1,2,3] or any(i >= j for i,j in matching):
        raise ValueError("Pairing must include all four visits once, in chronological contrasts")
    observed = contrast(levels, matching)
    observed_p90 = np.percentile(abs(observed), 90, axis=0)
    if np.any(observed_p90 <= 0):
        raise ValueError("Observed P90 must be positive")
    records.append({"matching": [[nights[i], nights[j]] for i,j in matching],
                    "observedP90DN": observed_p90.tolist(), "observed": evaluate(observed),
                    "substitutions": []})
np.testing.assert_allclose(contrast(levels, matchings[0]), original_detrend(levels), rtol=0, atol=1e-10)
np.testing.assert_allclose(records[0]["observed"][0]["scores"], baseline["baselineScores"], rtol=0, atol=1e-10)
old_cases = {(case["bias"], case["flat"]):case for case in baseline["substitutions"]}
for b, f in product(range(len(nights)), repeat=2):
    calibrated = env["substitutes"](b, f)
    bias, flat = env["bias_ids"][b]["id"], env["flat_ids"][f]["id"]
    for index, (matching, record) in enumerate(zip(matchings, records, strict=True)):
        changed = contrast(calibrated, matching)
        original = contrast(levels, matching)
        ratio = np.percentile(abs(changed-original), 90, axis=0) / record["observedP90DN"]
        views = evaluate(changed)
        if index == 0:
            old = old_cases[bias, flat]
            np.testing.assert_allclose(ratio, old["fractionsOfObservedP90"], rtol=0, atol=1e-10)
            np.testing.assert_allclose(views[0]["scores"], old["scores"], rtol=0, atol=1e-10)
            if views[0]["improvedHeldSectors"] != old["sectorsWithImprovedHeldPrediction"]:
                raise ValueError("Prior sector direction differs")
        record["substitutions"].append({"bias": bias, "flat": flat, "ratios": ratio.tolist(), "views": views})

for record in records:
    ratios = np.array([s["ratios"] for s in record["substitutions"]])
    record["ratioSpanByPair"] = np.stack((np.min(ratios,axis=0),np.max(ratios,axis=0)),axis=-1).tolist()
    record["aboveTenPercentCountsByPair"] = np.count_nonzero(ratios > .1, axis=0).tolist()
    count = [[len(v["improvedHeldSectors"]) for v in s["views"]] for s in record["substitutions"]]
    record["improvedHeldSectorCountSpanByAssignment"] = np.stack((np.min(count,axis=0),np.max(count,axis=0)),axis=-1).tolist()
report = {"schema": plan["schema"], "protocolSha256": authority, "cells": len(levels),
          "priorScoresAndCalibrationRatiosReproduced": True, "matchings": records,
          "nativeExecutions": 0, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n")

