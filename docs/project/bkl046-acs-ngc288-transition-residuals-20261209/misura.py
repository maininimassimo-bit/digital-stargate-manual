"""Audit signed transition residuals without changing the existing ACS fits."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import tempfile
import sys
import warnings

ROOT=Path(__file__).parent
PLAN="f31db80c996a2d05925206ded1fca1bbcaf06a0ffb3486edcdbbe3a169a9f94d"


def checked(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def metric(np, distance,valid, truth, composites, plan):
    lo,hi=plan["referenceDistancePx"]
    inner,outer=plan["transitionDistancePx"]
    control=valid & (distance>=lo) & (distance<=hi)
    transition=valid & (distance>inner) & (distance<=outer)
    base=composites["direct"]-truth
    if int(control.sum())<plan["minimumReferencePixels"] or int(transition.sum())<plan["minimumTransitionPixels"]:
        return dict(status="SUPPORT",controlPixels=int(control.sum()),transitionPixels=int(transition.sum()))
    if any(not np.array_equal(candidate[control],composites["direct"][control])
           for candidate in composites.values()):
        raise ValueError("Exterior reference pixels differ")
    center=float(np.median(base[control]))
    sigma=float(1.4826*np.median(np.abs(base[control]-center)))
    if not sigma>0:
        return dict(status="INVALID_SCALE",controlPixels=int(control.sum()),transitionPixels=int(transition.sum()))
    support=np.lib.stride_tricks.sliding_window_view(valid,(3,3)).all(axis=(-1,-2)) & transition[1:-1,1:-1]
    threshold=plan["thresholdScale"]
    summary={}
    for role,model in composites.items():
        residual=(model-truth-center)/sigma
        local=np.lib.stride_tricks.sliding_window_view(residual,(3,3)).reshape(*support.shape,9)[support]
        middle=local[:,4]
        peers=local[:,[0,1,2,3,5,6,7,8]]
        lo_count=int(np.sum((middle < -threshold) & (middle < peers.min(axis=1))))
        hi_count=int(np.sum((middle > threshold) & (middle > peers.max(axis=1))))
        selected=residual[transition]
        summary[role]=dict(medianAbsolute=float(np.median(abs(selected))),
                           positiveTail=float(np.mean(selected>threshold)),
                           negativeTail=float(np.mean(selected< -threshold)),
                           positiveLocalMaxima=hi_count,negativeLocalMinima=lo_count,
                           signedP10=float(np.quantile(selected,.1)),signedP90=float(np.quantile(selected,.9)))
    return dict(status="MEASURED",controlPixels=int(control.sum()),transitionPixels=int(transition.sum()),
                localSupportPixels=int(support.sum()),referenceMedian=center,referenceScale=sigma,methods=summary)


def main(prior,runtime,output):
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning

    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    plan=json.loads(checked(ROOT/"protocollo.json",PLAN))
    engine=prior/"misura.py"
    source=checked(engine,plan["engineSha256"]).decode()
    expected=json.loads(checked(prior/"riscontro.json",plan["priorReportSha256"]))
    token="    pairs=((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1]))"
    if source.count(token)!=1:
        raise ValueError("Frozen instrumentation point differs")
    captured=[]
    def record(*args):
        captured.append(metric(np,*args,plan))
    scope=dict(__file__=str(engine),__name__="observed_transition_replay",capture_transition=record)
    source=source.replace(token,"    capture_transition(distance,valid,truth,composites)\n"+token)
    exec(compile(source,str(engine),"exec"),scope)
    home=ROOT.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="replay-ngc288-",dir=home) as tmp:
        target=Path(tmp).resolve(strict=True)
        if target.parent!=home or not target.name.startswith("replay-ngc288-"):
            raise ValueError("Unexpected temporary directory")
        report=target/"riscontro.json"
        scope["main"](report,fits,WCS,np)
        if json.loads(report.read_bytes())!=expected:
            raise ValueError("Existing recomposition did not reproduce")
    witnessed=[dict(root=row["root"],source=row["source"],donor=trial["donor"],
                    reference=trial["reference"],skyAnnulusPx=trial["skyAnnulusPx"])
               for row in expected["records"] for trial in row.get("trials",[]) if trial["status"]=="MEASURED"]
    if len(captured)!=len(witnessed) or len(witnessed)!=40:
        raise ValueError("Matched case denominator differs")
    data=[dict(case,**measured) for case,measured in zip(witnessed,captured,strict=True)]
    keep=[r for r in data if r["status"]=="MEASURED"]
    effects={}
    for role in ("gaia","wing"):
        fields={}
        for meas in ("medianAbsolute","positiveTail","negativeTail","positiveLocalMaxima","negativeLocalMinima"):
            rows=[r["methods"][role][meas]-r["methods"]["direct"][meas] for r in keep]
            grouped=defaultdict(list)
            for record,value in zip(keep,rows,strict=True):
                grouped[record["root"],record["source"]].append(value)
            values=[median(v) for v in grouped.values()]
            fields[meas]=dict(caseDeltaMedian=median(rows),sourceVisitDeltaMedian=median(values),
                              lower=sum(v<0 for v in rows),higher=sum(v>0 for v in rows),
                              sourceVisitLower=sum(v<0 for v in values),sourceVisitHigher=sum(v>0 for v in values))
        effects[role]=fields
    result=dict(schema=plan["schema"],planSha256=PLAN,priorReproduced=True,caseCount=len(witnessed),
                records=data,endpointStatuses=dict(Counter(r["status"] for r in data)),summary=effects,
                distinctSourceVisits=len({(r["root"],r["source"]) for r in keep}),nativeExecutions=0,
                independentNewField=False,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
