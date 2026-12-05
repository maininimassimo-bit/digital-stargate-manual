
from hashlib import sha256
from pathlib import Path
import contextlib,io,json,sys
source,reported_scope,*args=sys.argv[1:]
script=Path(source).read_text(encoding="utf-8-sig")
pins={"shared":"f7b0233b036eb54828821af6c01c33415969b8bfaad3889354c322e1b3772492",
      "separate":"dfe9b1ad212416ad531e1e2dd6b17e4aba4d42d207ab1edd97f76ae49bc8405c"}
assert sha256(Path(source).read_bytes()).hexdigest()==pins[reported_scope]
start='            out.append(dict('
assert script.count(start)==1
extra="""            holdout=interior&~train&~mask&expand(expand(mask))
            observed=clipped[interior&~mask]
            observed_span=float(np.quantile(observed,.90)-np.quantile(observed,.10))
            holdout_count=int(holdout.sum())
            eligible_error=None
            if holdout_count>=12 and observed_span>0:
                eligible_error=float(np.sqrt(np.mean((match[holdout]-clipped[holdout])**2))/observed_span)
"""
script=script.replace(start,extra+start+"holdoutPixels=holdout_count,guideHoldoutRms=eligible_error,")
old=sys.argv[:]
sys.argv=[source,*args]
try:
    with contextlib.redirect_stdout(io.StringIO()) as buffer:
        exec(compile(script,source,"exec"),{"__name__":"fixed_instrumented_experiment"})
finally:
    sys.argv=old
upstream=json.loads(buffer.getvalue())
details=[]
for row in upstream["rows"]:
    baseline,repair=row["methods"]["clippedOnly"],row["methods"]["hard"]
    key1="boundaryGradientRmsRelativeToSpan"
    key2="clippedRmsRelativeToSpan"
    details.append(dict(originYX=row["originYX"],targetEpoch=row.get("targetEpoch"),capQuantile=row["capQuantile"],
                        guideShiftBinnedPixels=row["guideShiftBinnedPixels"],holdoutPixels=row["holdoutPixels"],
                        guideHoldoutRms=row["guideHoldoutRms"],
                        jointImprovement=repair[key1]<baseline[key1] and repair[key2]<baseline[key2]))
summary={}
for tolerance in (.10,.20,.30):
    accepted=[r for r in details if r["guideHoldoutRms"] is not None and r["guideHoldoutRms"]<=tolerance]
    success=sum(r["jointImprovement"] for r in details)
    true_accept=sum(r["jointImprovement"] for r in accepted)
    summary[str(tolerance)]=dict(accepted=len(accepted),beneficial=true_accept,
                                nonBeneficial=len(accepted)-true_accept,
                                beneficialDeclined=success-true_accept)
out=dict(schema="BKL046_IC1805_CLIP_GUIDE_HOLDOUT_V1",scope=reported_scope,parentCodeSha256=pins[reported_scope],
         decisionUsesOnlyObservedUnclippedPixels=True,thresholds=summary,comparisons=len(details),
         insufficientHoldout=sum(r["guideHoldoutRms"] is None for r in details),
         beneficialWithoutGate=sum(r["jointImprovement"] for r in details),cases=details,
         nativeRun=False,scientificClosures=0)
print(json.dumps(out,sort_keys=True,separators=(",",":")))
