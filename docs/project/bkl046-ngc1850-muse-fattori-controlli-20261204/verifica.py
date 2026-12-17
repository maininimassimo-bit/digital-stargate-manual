"""Compare the F673N/F656N shift with MUSE controls over the frozen factorial grid."""
from hashlib import sha256
from itertools import combinations, product
import json
from math import log
from pathlib import Path
from statistics import median
import sys
from textwrap import dedent

CONTROL_CODE = "22cbdeab85a6e3862f44efd534899bac596d32a997f8786195d754a43a489f5b"
CONTROL_REPORT = "9a4360c07bb5fb05fd9879f0d42a3edca4f5ce25a2b602767c3a72a0645add86"
FACTOR_PLAN = "4f30a0e32299e4f05e7f394b2430ab2eb09e13293f231e63db662e3f367f5415"
FACTOR_FITS = "208673a5cfc11d9d3b3abe2f2ea4ba2740037448b529151d9644651a8405c65d"
TARGETS = ("4661271076597871488", "4661271072268077952")
FACTORS = ("radiusArcsec", "moffatBeta", "backgroundDegree")


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def extract(archive, work, runtime, support, out, grid):
    path = work/"misura.py"
    source = checked(path, CONTROL_CODE).decode()
    prelude, start, body = source.partition("def main():\n")
    body, end, _ = body.partition("\n    result = []")
    if not start or not end:
        raise ValueError("Frozen extraction body changed")
    body = dedent(body)
    line = 'model, base, bands, fits = (ctx[k] for k in ("model", "base", "bands", "fits"))'
    if body.count(line) != 1:
        raise ValueError("Frozen model declaration changed")
    body = body.replace(line, line + '\nmodel["extract"].__globals__["MODELS"] = chosen_grid')
    previous = sys.argv
    ns = {"__name__": "pinned_control_extract", "__file__": str(path), "chosen_grid": tuple(grid)}
    try:
        sys.argv = [str(path), str(archive), str(work), str(runtime), str(support), str(out)]
        exec(compile(prelude+"\n"+body, str(path), "exec"), ns)
    finally:
        sys.argv = previous
    return ns["fits_models"]


def ratio_log(obs, model):
    row = obs[model]
    if not row["eligible"]:
        return None
    counts = row["filters"]
    return log(counts["F673N"]["counts"]/counts["F656N"]["counts"])


def main():
    archive, runtime, support, out = map(Path, sys.argv[1:])
    work = archive/"BKL046-NGC1850-MUSE-spettri-controlli-20261204"
    factors = archive/"BKL046-NGC1850-MUSE-fattori-estrazione-20261203"
    baseline = json.loads(checked(work/"riscontro.json", CONTROL_REPORT))
    plan = json.loads(checked(factors/"protocollo.json", FACTOR_PLAN))
    target_output = json.loads(checked(factors/"riscontro.json", FACTOR_FITS))
    levels = [plan[name] for name in FACTORS]
    grid = list(product(*levels))
    if len(grid) != 12:
        raise ValueError("Unexpected factorial design")
    controls = extract(archive, work, runtime, support, out, grid)
    original = baseline["extracted"]
    for pid, objects in original.items():
        for sid, results in objects.items():
            for model, before in results.items():
                after = controls[pid][sid][model]
                if before["eligible"] != after["eligible"]:
                    raise ValueError("Original model eligibility changed")
                for name, flux in before["filters"].items():
                    if abs(after["filters"][name]["counts"]/flux["counts"] - 1) > 1e-10:
                        raise ValueError("Original synthetic count changed")
    target = target_output["fittedModels"]
    reference = baseline["reference"]
    if reference != target_output["reference"] or set(target) != set(controls):
        raise ValueError("Visit roster changed")
    comparisons = []
    summaries = []

    for visit in target_output["rows"]:
        pid, when = visit["product"], visit["midUtc"]
        models = {}
        for config in grid:
            key = "/".join(map(str, config))
            target_changes, control_changes = {}, {}
            for sources, collection in ((TARGETS, target), (baseline["controls"], controls)):
                destination = target_changes if collection is target else control_changes
                for sid in sources:
                    a, b = [ratio_log(collection[product][sid], key) for product in (pid, reference)]
                    if a is not None and b is not None:
                        destination[sid] = a-b
            contrast = (target_changes[TARGETS[0]]-target_changes[TARGETS[1]]
                        if len(target_changes) == 2 else None)
            all_pairs = {(a,b): control_changes[a]-control_changes[b] for a,b in combinations(sorted(control_changes), 2)}
            extreme = max(map(abs, all_pairs.values())) if all_pairs else None
            models[config] = (contrast, all_pairs)
            comparisons.append(dict(utc=when, model=key, targetLog=contrast,
                controls=control_changes, allThreeControls=len(control_changes)==3,
                targetOutsideControlGap=(abs(contrast)>extreme if contrast is not None and extreme is not None else None)))

        steps = []
        for config in grid:
            before, controls_before = models[config]
            if before is None:
                continue
            for i, name in enumerate(FACTORS):
                previous_index = levels[i].index(config[i])
                if previous_index+1 >= len(levels[i]):
                    continue
                other = config[:i]+(levels[i][previous_index+1],)+config[i+1:]
                after, controls_after = models[other]
                if after is None:
                    continue
                common = controls_before.keys() & controls_after.keys()
                gap_changes = [abs(controls_after[k]-controls_before[k]) for k in common]
                steps.append(dict(factor=name, fromModel="/".join(map(str, config)),
                                  toModel="/".join(map(str, other)), targetEffect=after-before,
                                  largestControlEffect=max(gap_changes, default=None)))
        valid = [r for r in comparisons if r["utc"]==when and r["targetLog"] is not None]
        summaries.append(dict(utc=when, usableTargetModels=len(valid),
            bothTargetAndThreeControls=sum(x["allThreeControls"] for x in valid),
            targetNegative=sum(x["targetLog"]<0 for x in valid),
            targetOutsideControlGaps=sum(x["targetOutsideControlGap"] is True for x in valid),
            targetLogRange=[min(x["targetLog"] for x in valid), max(x["targetLog"] for x in valid)],
            factorSteps=steps))
    result=dict(schema="BKL046_NGC1850_MUSE_CONTROL_FACTORIAL_V1", controlReportSha256=CONTROL_REPORT,
                factorPlanSha256=FACTOR_PLAN, factorTargetReportSha256=FACTOR_FITS,
                comparisons=comparisons, summaries=summaries, originalControlModelsReproduced=True,
                brightnessMatched=False, scientificClosures=0, nativePixInsightRuns=0)
    with out.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False), file=f)
    print(json.dumps([{k:v for k,v in row.items() if k != "factorSteps"} for row in summaries]))


if __name__ == "__main__":
    main()
