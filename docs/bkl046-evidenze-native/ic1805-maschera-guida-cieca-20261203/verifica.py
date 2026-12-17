"""Diagnostic cross-fit: select cells using a disjoint guide pair without a truth mask."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


helper, previous, dlls, output = map(Path, sys.argv[1:])
raw = helper.read_bytes()
assert sha256(raw).hexdigest() == "92e98a722fe5e361b727891a43919ad7ba43ecac2971892382ed22d5fa4024ca"
box = {"__name__": "frozen_helper"}
exec(compile(raw, str(helper), "exec"), box)
ctx = box["context"](previous, dlls)
np = ctx["np"]
design = ctx["design"]
images = ctx["images"]
base = ctx["basis"][ctx["common"], :3]
gram = base.T @ base
cases = [(row["referenceIndex"], row["targetIndex"]) for row in ctx["original"]["cases"]]
references = sorted({ref for ref, _ in cases})
assert len(references) == 3 and not set(references) & {target for _, target in cases}
THRESHOLD_MAD = 2.5
MINIMUM_CELLS = 6


def bins_for(left, right):
    delta = images[right] - images[left]
    return [delta[g][ok] for g, ok in zip(ctx["groups"], ctx["support"], strict=True)]


def fit(cells, data, terms):
    coefficient, _, rank, _ = np.linalg.lstsq(design[cells, :terms], data[cells], rcond=None)
    if rank != terms:
        raise ValueError("Fit does not have full rank")
    return coefficient


def blind_mask(guide):
    # The guide contains the synthetic signal but the estimator sees only its observed cell medians.
    low = np.quantile(guide, 0.1)
    high = np.quantile(guide, 0.9)
    seed = (guide >= low) & (guide <= high)
    model = fit(seed, guide, 3)
    residual = guide - design[:, :3] @ model
    center = np.median(residual)
    mad = np.median(np.abs(residual - center))
    if not np.isfinite(mad) or mad <= 0:
        raise ValueError("Degenerate guide residual scale")
    clean = residual <= center + THRESHOLD_MAD * 1.4826 * mad
    count = min(int((clean & test).sum()) for fold in ctx["folds"].values() for test in (fold, ~fold))
    return clean, count


rows = defaultdict(list)
for ref, target in cases:
    first, second = [other for other in references if other != ref]
    guide = bins_for(first, second)
    target_bins = bins_for(ref, target)
    for name, template in ctx["templates"].items():
        signal = template["bins"]
        truth = np.array([np.max(cell) for cell in signal])
        aperture = template["aperture"]
        proxy = base[aperture].sum(axis=0) / template["samples"][aperture].sum()
        energy = float(template["samples"] @ template["samples"])
        directions = []
        for sign in (1, -1):
            guide_obs = ctx["medians"]([sign * x + s for x, s in zip(guide, signal, strict=True)])
            background, min_count = blind_mask(guide_obs)
            failures = int(np.sum(background & (truth > 0.05 * ctx["p"]["injectionPeakADU"])))
            baseline = ctx["medians"]([sign*x for x in target_bins])
            injected = ctx["medians"]([sign*x+s for x,s in zip(target_bins,signal,strict=True)])
            scores = {}
            if min_count >= MINIMUM_CELLS:
                for method, terms in (("offset",1),("plane",3)):
                    diff = fit(background, baseline, terms) - fit(background, injected, terms)
                    flux = float(proxy[:terms] @ diff)
                    error = float(np.sqrt(diff @ gram[:terms,:terms] @ diff / energy))
                    scores[method] = {"absRelativeFluxError": abs(flux), "relativeL2": error,
                                      "jointPass": max(abs(flux), error) <= 0.05}
            directions.append({"foldMinimum": min_count, "selected": int(background.sum()),
                               "contaminated": failures, "models": scores})
        rows[name].append((target, directions))

result = {}
for name, trials in sorted(rows.items()):
    assert len(trials) == 72
    directions = [row for _, pair in trials for row in pair]
    scored = [(target,pair) for target,pair in trials if all(row["models"] for row in pair)]
    methods = {}
    for method in ("offset","plane"):
        paired = [(target, all(row["models"][method]["jointPass"] for row in pair)) for target, pair in scored]
        targets = {target for target, _ in trials}
        measurements = [row["models"][method] for row in directions if row["models"]]
        methods[method] = {
            "jointPassPairs": sum(passed for _, passed in paired),
            "targetFramesPassingAllThreeReferences": sum(
                sum(t == target and passed for t, passed in paired) == 3 for target in targets
            ),
            "worstFluxError": max(row["absRelativeFluxError"] for row in measurements),
            "worstRelativeL2": max(row["relativeL2"] for row in measurements),
        }
    result[name] = {"bothDirectionsEvaluable": len(scored),
                    "medianSelectedCells": median(row["selected"] for row in directions),
                    "medianOracleContaminatedCellsSelected": median(row["contaminated"] for row in directions),
                    "methods": methods}

with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_IC1805_DISJOINT_GUIDE_MASK_OFFLINE_V1",
                   guideAndScoredPairShareFrames=False, sameSyntheticPatternInBothPairs=True,
                   thresholds=dict(guideRobustSigma=THRESHOLD_MAD,minimumCellsPerFold=MINIMUM_CELLS),
                   cases=504, result=result, nativeExecutions=0, scientificClosures=0),
              stream, sort_keys=True, indent=2, allow_nan=False)
    stream.write("\n")

