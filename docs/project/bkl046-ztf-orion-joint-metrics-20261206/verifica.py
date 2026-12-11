"""Joint PSF-moment and photometry analysis on Orion held-out common Gaia stars."""
from collections import Counter
from hashlib import sha256
import json
from math import isclose, isfinite
from pathlib import Path
import sys

HERE=Path(__file__).parent
RECIPES=("unconvolved","header","trainingMoments")
COLUMNS=("momentArcsec2","fluxRadius3","fluxRadius7")

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

def pinned(path,expected):
    raw=path.read_bytes()
    require(sha256(raw).hexdigest()==expected,"INPUT_PIN: "+path.name)
    return json.loads(raw)

def quantile(values,q):
    data=sorted(values)
    pos=(len(data)-1)*q
    a=int(pos)
    b=min(a+1,len(data)-1)
    return data[a]+(data[b]-data[a])*(pos-a)

def errors(row,fold):
    out={}
    for i,recipe in enumerate(RECIPES):
        scales=fold["statistics"][recipe]["trainFluxScale"]
        require(all(isfinite(scales[r]) and scales[r]>0 for r in ("3","7")),"INVALID_TRAINING_SCALE")
        values=(abs(row["moments"][i]),*(abs(row["ratios"][i][r]/scales[r]-1) for r in ("3","7")))
        require(all(isfinite(x) for x in values),"NONFINITE_TEST_ERROR")
        out[recipe]=values
    return out

def comparison(rows, ids, control, quantiles):
    empirical=[rows[star]["trainingMoments"] for star in ids]
    baseline=[rows[star][control] for star in ids]
    per_star=[]
    for a,b in zip(empirical,baseline,strict=True):
        per_star.append(tuple((x<y)-(x>y) for x,y in zip(a,b,strict=True)))
    frequencies=Counter(sum(x==1 for x in s) for s in per_star)
    return dict(
        strictWinIds=[star for star,s in zip(ids,per_star,strict=True) if s==(1,1,1)],
        atLeastOneWinNoLoss=sum(min(s)>=0 and max(s)>0 for s in per_star),
        atLeastOneLossNoWin=sum(max(s)<=0 and min(s)<0 for s in per_star),
        improvedMetricCounts={str(i):frequencies[i] for i in range(4)},
        perMetric={name:dict(wins=sum(s[i]>0 for s in per_star),ties=sum(s[i]==0 for s in per_star),
                            losses=sum(s[i]<0 for s in per_star),
                            quantileDeltas={str(q):quantile([r[i] for r in empirical],q)-
                                                  quantile([r[i] for r in baseline],q) for q in quantiles})
                   for i,name in enumerate(COLUMNS)})

def jackknife(prepared,ids,control):
    deltas=[{name:[] for name in COLUMNS} for _ in prepared]
    wins_across=[]
    for removed in ids:
        kept=[star for star in ids if star!=removed]
        after=[comparison(rows,kept,control,(0.9,)) for rows in prepared]
        wins_across.append(len(set(after[0]["strictWinIds"])&set(after[1]["strictWinIds"])))
        for delta,row in zip(deltas,after,strict=True):
            for name in COLUMNS:
                delta[name].append(row["perMetric"][name]["quantileDeltas"]["0.9"])
    return dict(
        jointWinsAcrossPairsRange=[min(wins_across),max(wins_across)],
        omittedEachOf=len(ids),
        pairP90DeltaRanges=[{name:dict(min=min(values),max=max(values),
                            lower=sum(x<0 for x in values),equal=sum(x==0 for x in values))
                            for name,values in row.items()} for row in deltas])

def analyze_fold(pairs,spec,quantiles,controls):
    g=spec["trainingGroup"]
    original=[]
    for pair in pairs:
        [fold]=[x for x in pair["comparison"]["folds"] if x["trainingGroup"]==g]
        rows={row["id"]:errors(row,fold) for row in fold["test"]}
        require(len(fold["test"])==len(rows)==fold["commonPhotometricTest"],"FROZEN_TEST_COUNT")
        original.append(rows)
    common=sorted(original[0].keys()&original[1].keys())
    require(common==spec["heldOutIds"] and len(common)==spec["sharedStars"],"HELDOUT_SUPPORT_PIN")
    # Verify the existing reference P90 for each metric, pair and recipe before deriving joint outcomes.
    for rows,published in zip(original,spec["pairMetrics"],strict=True):
        for recipe in RECIPES:
            for i,name in enumerate(COLUMNS):
                got=quantile([rows[sid][recipe][i] for sid in common],0.9)
                require(isclose(got,published["p90"][recipe][name+"P90"],abs_tol=1e-12,rel_tol=0),
                        "FROZEN_P90_MISMATCH")
    answer={}
    for control in controls:
        results=[comparison(rows,common,control,quantiles) for rows in original]
        durable=sorted(set(results[0]["strictWinIds"])&set(results[1]["strictWinIds"]))
        answer[control]=dict(
            pairs=[dict(exposures=pair["referenceIds"],**result) for pair,result in zip(pairs,results,strict=True)],
            jointWinIdsAcrossPairs=durable, jointWinCountAcrossPairs=len(durable),
            leaveOneGaiaIdOut=jackknife(original,common,control))
    return dict(trainingGroup=g,stars=len(common),heldOutIds=common,results=answer)

def main(source, baseline, output):
    spec_raw=(HERE/"protocollo.json").read_bytes()
    spec=json.loads(spec_raw)
    parent=pinned(source,spec["sourceSha256"])
    old=pinned(baseline,spec["baselineSha256"])
    require(parent["schema"]=="BKL046_ZTF_UNTESTED_NIGHT_PAIRS_MEASUREMENT_V1" and
            old["schema"]=="BKL046_ZTF_ORION_SHARED_HELDOUT_STARS_V1" and
            old["sourceSha256"]==spec["sourceSha256"] and not parent["nativePixInsightExecution"],
            "INPUT_SCOPE")
    [orion]=[x for x in parent["fields"] if x["field"]=="Orion"]
    pairs=orion["pairs"]
    require(len(pairs)==2 and len({ref[:8] for pair in pairs for ref in pair["referenceIds"]})==4,"NIGHT_SCOPE")
    [early,later]=old["folds"]
    require(not (set(early["heldOutIds"])&set(later["heldOutIds"])),"FOLD_OVERLAP")
    folds=[analyze_fold(pairs,fold,spec["tailQuantiles"],spec["comparators"]) for fold in old["folds"]]
    result=dict(schema="BKL046_ZTF_ORION_JOINT_HELDOUT_RESULT_V1",sourceSha256=spec["sourceSha256"],
                baselineSha256=spec["baselineSha256"],protocolSha256=sha256(spec_raw).hexdigest(),
                previousCommonSupportP90Reproduced=True,trainingScalesChanged=False,
                folds=folds,nativePixInsightExecution=False,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")

if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
