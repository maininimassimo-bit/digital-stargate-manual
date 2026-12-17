"""Use only observable training pixels to align the independent IC1805 guide."""

import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median
import sys


SOURCE_PIN = "dfe9b1ad212416ad531e1e2dd6b17e4aba4d42d207ab1edd97f76ae49bc8405c"
OUTCOMES_PIN = "7756efe3a37877103207439a52853c6a39f0cbcedf1c809ac3e4c1c9f7319fd9"
METRICS = ("clippedRmsRelativeToSpan", "boundaryGradientRmsRelativeToSpan")
INSERT = """
            def translate(data, delta, axis):
                return (1-abs(delta))*data+abs(delta)*np.roll(data,1 if delta>=0 else -1,axis)
            trial=[]
            fit_values=clipped[allowed]
            grid=(-.75,-.5,-.25,0.,.25,.5,.75)
            for dy in grid:
                for dx in grid:
                    remapped=translate(translate(shifted,dy,0),dx,1)
                    model=np.column_stack([np.ones(allowed.sum()),remapped[allowed]])
                    weights,*_=np.linalg.lstsq(model,fit_values,rcond=None)
                    predicted=weights[0]+weights[1]*remapped
                    train_rms=float(np.mean((predicted[allowed]-fit_values)**2))
                    trial.append((train_rms,abs(dx)+abs(dy),dy,dx,predicted))
            fit_rms,_,dy,dx,aligned=min(trial,key=lambda row:row[:4])
            adjusted_hard=np.where(mask,aligned,clipped)
            adjusted_feather=np.where(boundary,.5*(aligned+clipped),adjusted_hard)
            holdout=interior&~train&~mask&expand(expand(mask))
            seen=clipped[interior&~mask]
            observed_span=float(np.quantile(seen,.90)-np.quantile(seen,.10))
            count=int(holdout.sum())
            held=None
            if count>=12 and observed_span>0:
                held={label:float(np.sqrt(np.mean((values[holdout]-clipped[holdout])**2))/observed_span)
                      for label,values in (("fixedWcs",match),("aligned",aligned))}
"""


def pinned(file, expected):
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unverified {file.name}")
    return raw


def replace_one(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise ValueError(f"Unexpected source shape at {anchor}")
    return source.replace(anchor, replacement)


def case_id(row):
    return (row["originYX"], row["targetEpoch"], row["capQuantile"], row["guideShiftBinnedPixels"])


def join_improves(left, right):
    return all(left[metric] < right[metric] for metric in METRICS)


def analyze(data, archived):
    rows = data["rows"]
    if len(rows) != len(archived["rows"]) or len(rows) != 96:
        raise ValueError("Unexpected coverage")
    for row, prior in zip(rows, archived["rows"]):
        if case_id(row) != case_id(prior) or any(row["methods"][m] != prior["methods"][m] for m in prior["methods"]):
            raise ValueError("Baseline did not reproduce")
    summaries = []
    for shift in (0., .25, .75):
        selection = [r for r in rows if r["guideShiftBinnedPixels"] == shift]
        comparable = [r["guideHoldout"] for r in selection if r["guideHoldout"] is not None]
        methods = {}
        for original, adjusted in (("hard", "alignedHard"), ("featherOne", "alignedFeather")):
            ratios = {method: {k: median(r["methods"][method][k] / r["methods"]["clippedOnly"][k]
                                        for r in selection) for k in METRICS} for method in (original, adjusted)}
            methods[adjusted] = {
                "fixedJointBetterThanClipped": sum(join_improves(r["methods"][original], r["methods"]["clippedOnly"])
                                                  for r in selection),
                "alignedJointBetterThanClipped": sum(join_improves(r["methods"][adjusted], r["methods"]["clippedOnly"])
                                                    for r in selection),
                "alignedJointBetterThanOwnFixedVariant": sum(join_improves(r["methods"][adjusted], r["methods"][original])
                                                             for r in selection),
                "medianRatiosToClipped": ratios,
            }
        summaries.append({
            "addedShiftX": shift, "cases": len(selection), "holdoutCases": len(comparable),
            "holdoutImproved": sum(r["aligned"] < r["fixedWcs"] for r in comparable),
            "holdoutMedian": {label: median(r[label] for r in comparable) for label in ("fixedWcs", "aligned")},
            "medianCorrectionYX": [median(r["fittedCorrectionYX"][axis] for r in selection) for axis in (0, 1)],
            "methods": methods,
        })
    return {
        "schema": "BKL046_IC1805_INDEPENDENT_GUIDE_TRAIN_ONLY_REGISTRATION_V1",
        "upstreamScriptSha256": SOURCE_PIN, "upstreamOutcomesSha256": OUTCOMES_PIN,
        "baselineReproducedExactly": True, "fitUsesOnlyObservedUnclippedTrainingPixels": True,
        "summary": summaries, "rows": rows, "nativeRun": False, "scientificClosures": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("source", "archived", "mosaic", "runtime", "frames", "confmaps", "output"):
        parser.add_argument(label, type=Path)
    args = parser.parse_args()
    source = pinned(args.source, SOURCE_PIN).decode("utf-8-sig").replace("\r\n", "\n")
    source = replace_one(source, "            out.append(dict(",
                         INSERT + "            out.append(dict(guideHoldout=held,holdoutPixels=count,"
                                  "fittedCorrectionYX=[dy,dx],")
    source = replace_one(source, '("clippedOnly",clipped),("hard",hard),("featherOne",feather)',
                         '("clippedOnly",clipped),("hard",hard),("featherOne",feather),'
                         '("alignedHard",adjusted_hard),("alignedFeather",adjusted_feather)')
    argv = sys.argv
    try:
        sys.argv = [str(x) for x in (args.source, args.mosaic, args.runtime, args.frames, args.confmaps)]
        with redirect_stdout(StringIO()) as capture:
            exec(compile(source, str(args.source), "exec"), {"__name__": "pinned_ic1805_source"})
        data = json.loads(capture.getvalue())
    finally:
        sys.argv = argv
    result = analyze(data, json.loads(pinned(args.archived, OUTCOMES_PIN)))
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
