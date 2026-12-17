"""Compare fixed image peak detections in a saturated-source recomposition trial."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import tempfile
import sys
import warnings

ROOT=Path(__file__).parent
PLAN="a23cc3bb4ae8aaf35f5e156aa2cb0e8057c74890be53f7012e57afed6ed3b4d6"


def checked(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def metric(inputs,np,csr,match,plan):
    distance, valid, truth, composites=inputs
    shape=(valid.shape[0]-2,valid.shape[1]-2,9)
    windows=np.lib.stride_tricks.sliding_window_view
    common=windows(valid,(3,3)).all(axis=(-1,-2))
    panel=distance[1:-1,1:-1]
    lo,hi=plan["noiseRingPx"]
    # Neighbors of exterior control centers must lie outside the changed pixels too.
    exterior=common&(panel>=lo)&(panel<=hi)&(windows(distance,(3,3)).min(axis=(-1,-2))>=3)
    residual=windows(composites["direct"]-truth,(3,3)).reshape(shape)
    neighbors=[0,1,2,3,5,6,7,8]
    ctrl=(residual[:,:,4]-np.median(residual[:,:,neighbors],axis=2))[exterior]
    if len(ctrl)<plan["minimumNoiseSupport"]:
        return dict(status="SUPPORT",externalControlPixels=len(ctrl))
    if any(not np.array_equal(windows(frame,(3,3))[exterior],windows(composites["direct"],(3,3))[exterior])
           for frame in composites.values()):
        raise ValueError("Shared reference detection contrast changed")
    sigma=float(1.4826*np.median(abs(ctrl-np.median(ctrl))))
    if not sigma>0:
        return dict(status="INVALID_SCALE",externalControlPixels=len(ctrl))
    inner,outer=plan["transitionPx"]
    collar=common&(panel>inner)&(panel<=plan["matchCollarPx"])
    focus=common&(panel>inner)&(panel<=outer)

    def locate(frame, threshold):
        values=windows(frame,(3,3)).reshape(shape)
        middle=values[:,:,4]
        neighbor=values[:,:,neighbors]
        return np.argwhere(collar & (middle>neighbor.max(axis=2))
                           & (middle-np.median(neighbor,axis=2)>threshold*sigma))

    levels={}
    for threshold in plan["thresholds"]:
        anchors=locate(truth,threshold)
        tested={}
        for name,candidate in composites.items():
            peaks=locate(candidate,threshold)
            squared=((peaks[:,None,:]-anchors[None,:,:])**2).sum(axis=2)
            if len(peaks) and len(anchors):
                peers=match(csr(squared<=plan["matchRadiusPx"]**2),perm_type="column")
            else:
                peers=np.full(len(peaks),-1)
            subject_mask=focus[tuple(peaks.T)]
            anchor_mask=focus[tuple(anchors.T)]
            covered=np.zeros(len(anchors),dtype=bool)
            covered[peers[peers>=0]]=True
            tested[name]=dict(candidatesInBand=int(subject_mask.sum()),referenceInBand=int(anchor_mask.sum()),
                              unmatchedInBand=int(np.sum(subject_mask&(peers<0))),
                              missedInBand=int(np.sum(anchor_mask&~covered)),
                              matchesInCollar=int(np.sum(peers>=0)))
        levels[threshold]=tested
    return dict(status="MEASURED",scale=sigma,externalControlPixels=len(ctrl),focusPixels=int(focus.sum()),levels=levels)


def main(prior,residuals,runtime,scipy,output):
    sys.path[:0]=[str(runtime),str(scipy)]
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_bipartite_matching
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    plan=json.loads(checked(ROOT/"protocollo.json",PLAN))
    engine=prior/"misura.py"
    source=checked(engine,plan["engineSha256"]).decode()
    expected=json.loads(checked(prior/"riscontro.json",plan["priorSha256"]))
    residual_audit=json.loads(checked(residuals,plan["residualAuditSha256"]))
    token="    pairs=((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1]))"
    if source.count(token)!=1:
        raise ValueError("Frozen instrumentation point differs")
    captured=[]
    def record(*args):
        captured.append(metric(args,np,csr_matrix,maximum_bipartite_matching,plan))
    scope=dict(__file__=str(engine),__name__="observed_peak_replay",capture_transition=record)
    source=source.replace(token,"    capture_transition(distance,valid,truth,composites)\n"+token)
    exec(compile(source,str(engine),"exec"),scope)
    home=ROOT.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="replay-ngc288-peaks-",dir=home) as tmp:
        target=Path(tmp).resolve(strict=True)
        if target.parent!=home or not target.name.startswith("replay-ngc288-peaks-"):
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
    residual=[r for r in residual_audit["records"] if r["status"]=="MEASURED"]
    if any(any(old[k]!=new[k] for k in ("root","source","donor","reference","skyAnnulusPx"))
           for old,new in zip(residual,data,strict=True)):
        raise ValueError("Residual diagnostic pairing differs")
    keep=[r for r in data if r["status"]=="MEASURED"]
    effects={}
    for level in plan["thresholds"]:
        effects[level]={}
        for method in ("direct","gaia","wing"):
            values=[r["levels"][level][method] for r in keep]
            effects[level][method]={k:sum(r[k] for r in values) for k in (
                        "candidatesInBand","referenceInBand","unmatchedInBand","missedInBand","matchesInCollar")}
            if method!="direct":
                directions=defaultdict(list)
                for r in keep:
                    after,before=(r["levels"][level][arm]["unmatchedInBand"] for arm in (method,"direct"))
                    directions[r["root"],r["source"]].append(after-before)
                effects[level][method]["sourceVisitHigher"]=sum(median(v)>0 for v in directions.values())
                effects[level][method]["sourceVisitLower"]=sum(median(v)<0 for v in directions.values())
    result=dict(schema=plan["schema"],planSha256=PLAN,priorReproduced=True,caseCount=len(witnessed),
                records=data,endpointStatuses=dict(Counter(r["status"] for r in data)),summary=effects,
                distinctSourceVisits=len({(r["root"],r["source"]) for r in keep}),nativeExecutions=0,
                astrophysicalFalseDetectionValidated=False,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
