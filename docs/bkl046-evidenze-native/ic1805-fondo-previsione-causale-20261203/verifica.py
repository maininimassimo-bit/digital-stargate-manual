"""Replay IC 1805 interpolation and test forecasts using only earlier exposures."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


root, dlls, output = map(Path, sys.argv[1:])
script = root / "verifica.py"
raw = script.read_bytes()
assert sha256(raw).hexdigest() == "9278330f72cfd3f4ef3d5cf124d27fd2f5c216d118f6d07ae484120f0cf68c6b"
old_raw = (root / "riscontro.json").read_bytes()
assert sha256(old_raw).hexdigest() == "735be0f2261d4a124a429c9fa9b5b93223eb842e64f616440d3eb7ba4d745097"
old = json.loads(old_raw)
head, anchor, _ = raw.decode("utf-8-sig").partition("    outcomes=[]\n")
assert anchor
namespace = {"__file__": str(script), "__name__": "frozen_input"}
argv = sys.argv
try:
    sys.argv = [str(script), str(dlls), "--verify"]
    exec(compile(head + "    return locals()\n", str(script), "exec"), namespace)
    context = namespace["main"]()
finally:
    sys.argv = argv
np = context["np"]
clock, order, fits_by_pair = (context[key] for key in ("clock","order","fits_by_pair"))
previous = {(r["reference"],r["target"]):r for r in old["trials"]}


def forecast_stats(a, b):
    return dict(whole=b["all"]["median"]<=.9*a["all"]["median"] and b["all"]["p90"]<=a["all"]["p90"],
                everyRegion=all(b[name]["median"]<=.9*a[name]["median"] and
                                b[name]["p90"]<=a[name]["p90"] for name in a if name!="all"))


def column(rows, method, profile):
    return {f:{stat: median(row["methods"][method][f][profile][stat] for row in rows)
               for stat in ("median","p90")} for f in ("all","left","right","top","bottom")}


result = []
for case in context["history"]["cases"]:
    ref, target = case["referenceIndex"], case["targetIndex"]
    entry = dict(reference=ref,target=target)
    result.append(entry)
    delta, med = context["sampled"](ref,target)
    before = [idx for idx in order if idx!=ref and clock[idx]<clock[target]]
    after = [idx for idx in order if idx!=ref and clock[idx]>clock[target]]
    historical = previous[ref,target]
    if before and after:
        left, right = before[-1], after[0]
        span = (clock[right]-clock[left]).total_seconds()
        weight = (clock[target]-clock[left]).total_seconds()/span
        interp = {label:(1-weight)*coef+weight*fits_by_pair[ref,right][label]
                  for label,coef in fits_by_pair[ref,left].items()}
        assert (left,right) == (historical["earlier"],historical["later"])
        assert context["residual"](med,interp) == historical["forecast"]
    else:
        assert historical["status"] == "NO_BRACKET"
    if clock[ref]>=clock[target]:
        entry["state"]="REFERENCE_NOT_AVAILABLE_YET"
        continue
    if not before:
        entry["state"]="NO_EARLIER_GUIDE"
        continue
    latest=before[-1]
    persist=fits_by_pair[ref,latest]
    coefficients={"lastEarlier":persist}
    entry.update(state="REPLAYED", earlierGuide=latest,
                 lagSeconds=(clock[target]-clock[latest]).total_seconds())
    if len(before)>1:
        older=before[-2]
        interval=(clock[latest]-clock[older]).total_seconds()
        scale=entry["lagSeconds"]/interval
        coefficients["trendEarlier"]={label:coef+scale*(coef-fits_by_pair[ref,older][label])
                                       for label,coef in persist.items()}
        entry.update(secondEarlierGuide=older, extrapolationRatio=scale)
    entry["methods"]={key:context["residual"](med,coef) for key,coef in coefficients.items()}
    protected=0
    for coefs in coefficients.values():
        for coef in coefs.values():
            correction=context["design_pixels"] @ coef
            before_signal=delta[context["common"]]-correction
            for signal, aperture in context["templates"].values():
                change=(delta[context["common"]]+signal)-correction-before_signal-signal
                fl=float(abs(change[aperture].sum()/signal[aperture].sum()))
                l2=float(np.linalg.norm(change)/np.linalg.norm(signal))
                assert max(fl,l2)<=.05
                protected+=1
    entry["fixedModelInjectionsPassed"]=protected

matched=[r for r in result if "trendEarlier" in r.get("methods",{})]
assert len(result)==72 and matched
stats={}
for method in ("lastEarlier","trendEarlier"):
    stats[method]=dict(
        onMatchedRows=len(matched),
        planeVsOwnOffsetWholePasses=sum(r["methods"][method]["all"]["passed"] for r in matched),
        planeVsOwnOffsetRegionPasses=sum(all(r["methods"][method][f]["passed"]
                  for f in r["methods"][method] if f!="all") for r in matched),
        residual={label:column(matched,method,label) for label in ("plane","offset")},
    )
trend_vs_persist={}
for model in ("plane","offset"):
    comparisons=[forecast_stats({f:scores[model] for f,scores in r["methods"]["lastEarlier"].items()},
                                 {f:scores[model] for f,scores in r["methods"]["trendEarlier"].items()})
                 for r in matched]
    trend_vs_persist[model]={key:sum(val[key] for val in comparisons) for key in ("whole","everyRegion")}
with output.open("x", encoding="utf-8", newline="\n") as file:
    json.dump(dict(schema="BKL046_IC1805_CAUSAL_BACKGROUND_FORECAST_V1",
                   retrospectiveInterpolationExactlyReplayed=72,
                   referenceAndGuidesStrictlyEarlier=True, trialCount=len(result),
                   unavailableReference=sum(r["state"]=="REFERENCE_NOT_AVAILABLE_YET" for r in result),
                   noEarlierGuide=sum(r["state"]=="NO_EARLIER_GUIDE" for r in result),
                   matchedPairs=len(matched), methods=stats, trendVsPersistence=trend_vs_persist,
                   fixedModelInjectionsPassed=sum(r.get("fixedModelInjectionsPassed",0) for r in result),
                   syntheticPassIsAlgebraicOnly=True, rows=result, scientificClosures=0,nativeExecutions=0),
              file,sort_keys=True,indent=2,allow_nan=False)
    file.write("\n")

