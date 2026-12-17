"""Bound the frozen pair median under arbitrary missing values."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ORIGINAL_REPORT="6e8ebffb71c4a712f7c919e75dcbf5a7d419211ebd410910ddbe0389c66e2967"


def require(condition,reason):
    if not condition:
        raise ValueError(reason)


def median_model(values,total):
    require(total%2==1 and total>=len(values),"PAIR_ROSTER")
    rank=(total+1)//2
    ordered=sorted(values)
    unknown=total-len(values)
    return dict(plannedPairs=total,measuredPairs=len(values),unknownPairs=unknown,
                completePlanMedianMinimumDn=ordered[rank-unknown-1] if rank>unknown else None,
                completePlanMedianMaximumDn=ordered[rank-1] if rank<=len(ordered) else None,
                minimumPositivePairs=sum(x>0 for x in ordered),
                maximumPositivePairs=sum(x>0 for x in ordered)+unknown)


def main(root,new,output):
    raw=(root/"riscontro.json").read_bytes()
    require(sha256(raw).hexdigest()==ORIGINAL_REPORT,"ORIGINAL")
    prior=json.loads(raw)
    latest=new.read_bytes()
    result=json.loads(latest)
    require(result["planSha256"]==prior["planSha256"] and result["nativeExecutions"]==0 and
            result["scientificClosures"]==0,"PLAN_SCOPE")
    pairs=list(zip(prior["pairs"],result["pairs"],strict=True))
    for before,after in pairs:
        require(all(before[key]==after[key] for key in ("group","baseline","comparison","year")),"PAIR_ID")
        if "comparisonMinusBaselineDn" in before:
            require(before==after,"PREVIOUS_MEASUREMENT_DRIFT")
    bounds={}
    for group in ("lunar","control"):
        group_pairs=[after for _,after in pairs if after["group"]==group]
        values=[p["comparisonMinusBaselineDn"] for p in group_pairs if "comparisonMinusBaselineDn" in p]
        bounds[group]=median_model(values,len(group_pairs))
    # Enumerate small cases against the order-statistic envelope using sentinel extremes.
    for values,total in (([1,3,7],5),([0,2,4,8],5),([1,3],5),([-5,5,7],3)):
        ordered=sorted(values)
        unknown=total-len(values)
        low=sorted(ordered+[-float("inf")]*unknown)[total//2]
        high=sorted(ordered+[float("inf")]*unknown)[total//2]
        limit=median_model(values,total)
        require(limit["completePlanMedianMinimumDn"]==(None if low==-float("inf") else low) and
                limit["completePlanMedianMaximumDn"]==(None if high==float("inf") else high),
                "RANK_REGRESSION")
    report=dict(schema="BKL046_ZTF_M20_FROZEN_PLAN_MISSING_VALUE_BOUNDS_V1",
                originalReportSha256=ORIGINAL_REPORT,expandedReportSha256=sha256(latest).hexdigest(),
                allPreviousMeasurementsExact=True,bounds=bounds,
                scope="Finite frozen roster; no assumptions about missing values",
                causalInference=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        writer.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
    print(json.dumps(bounds,sort_keys=True))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))