"""Test known-source detection on the frozen NGC288 recomposition images."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import sys
import warnings

ROOT=Path(__file__).parent
PLAN="0ac33cf930b599041e1645e1ef4a445bc8f58ab9c38f570dec6ce9499cb8c37f"


def checked(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def check_site(np,values,valid,cy,cx,phase,model,threshold):
    dx,dy=phase
    center=values[cy-2:cy+3,cx-2:cx+3]+model
    use=valid[cy-2:cy+3,cx-2:cx+3]
    for ky in (-1,0,1):
        for kx in (-1,0,1):
            if (kx-dx)**2+(ky-dy)**2>1:
                continue
            cut=center[ky+1:ky+4,kx+1:kx+4].ravel()
            roi=use[ky+1:ky+4,kx+1:kx+4]
            if not roi.all():
                continue
            adj=cut[[0,1,2,3,5,6,7,8]]
            if cut[4]>adj.max() and cut[4]-np.median(adj)>threshold:
                return True
    return False


def inject(np,dist,valid,truth,composites,scale,plan):
    y,x=np.indices(valid.shape)
    cy,cx=(np.array(valid.shape)-1)/2
    angles=np.mod(np.arctan2(y-cy,x-cx),2*np.pi)
    sectors=np.floor(angles*plan["locationSectors"]/(2*np.pi)).astype(int)
    support=np.zeros_like(valid)
    support[2:-2,2:-2]=np.lib.stride_tricks.sliding_window_view(valid,(5,5)).all(axis=(-1,-2))
    frames=dict(**composites,reference=truth)
    axis=np.arange(-2,3)
    yy,xx=np.meshgrid(axis,axis,indexing="ij")
    threshold=plan["thresholdInRobustScales"]*scale
    zero=np.zeros((5,5))
    points=[]
    for band,(lo,hi) in plan["locationBands"].items():
        for sec in range(plan["locationSectors"]):
            allowed=support&(dist>lo if band=="exterior" else dist>=lo)&(dist<=hi)&(sectors==sec)
            choices=np.argwhere(allowed)
            if not len(choices):
                continue
            expected=(sec+.5)*2*np.pi/plan["locationSectors"]
            py,px=min((tuple(v) for v in choices),
                      key=lambda q:(abs(dist[q]-(lo+hi)/2),abs(angles[q]-expected),*q))
            phase=plan["phases"][sec%len(plan["phases"])]
            dx,dy=phase
            profile=np.exp(-4*np.log(2)*((xx-dx)**2+(yy-dy)**2)/plan["templateFwhmPx"]**2)
            center_block=profile[1:4,1:4].ravel()
            contrast=center_block[4]-np.median(center_block[[0,1,2,3,5,6,7,8]])
            baseline={role:check_site(np,frm,valid,py,px,phase,zero,threshold) for role,frm in frames.items()}
            recovery={}
            for level in plan["contrastLevels"]:
                additive=profile*level*scale/contrast
                recovery[level]={role:check_site(np,frm,valid,py,px,phase,additive,threshold)
                                 for role,frm in frames.items()}
            points.append(dict(band=band,sector=sec,y=int(py),x=int(px),distancePx=float(dist[py,px]),
                               phase=phase,baseline=baseline,baselineClean=not any(baseline.values()),
                               recovered=recovery))
    return points


def main(prior,detector,runtime,scipy,output):
    sys.path[:0]=[str(runtime),str(scipy)]
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS,FITSFixedWarning
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_bipartite_matching
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    plan=json.loads(checked(ROOT/"protocollo.json",PLAN))
    engine=prior/"misura.py"
    source=checked(engine,plan["recompositionEngine"]).decode()
    expected=json.loads(checked(prior/"riscontro.json",plan["recompositionReport"]))
    previous=json.loads(checked(detector/"riscontro.json",plan["detectorReport"]))
    detector_plan=json.loads(checked(detector/"protocollo.json",plan["detectorProtocol"]))
    path=detector/"misura.py"
    shape=ast.parse(checked(path,plan["detectorCode"]).decode())
    metric,=[node for node in shape.body if isinstance(node,ast.FunctionDef) and node.name=="metric"]
    symbols={}
    exec(compile(ast.Module(body=[metric],type_ignores=[]),str(path),"exec"),symbols)
    token="    pairs=((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1]))"
    if source.count(token)!=1:
        raise ValueError("Frozen instrumentation point differs")
    captured=[]
    def record(*args):
        reference=symbols["metric"](args,np,csr_matrix,maximum_bipartite_matching,detector_plan)
        raw=json.dumps(reference,sort_keys=True,allow_nan=False)
        old={k:previous["records"][len(captured)][k] for k in reference}
        if json.loads(raw)!=old:
            raise ValueError("Existing peak detector did not reproduce")
        points=inject(np,*args,reference["scale"],plan) if reference["status"]=="MEASURED" else []
        captured.append(dict(status=reference["status"],injectionSites=points))
    scope=dict(__file__=str(engine),__name__="ngc288_injection_replay",capture_transition=record)
    source=source.replace(token,"    capture_transition(distance,valid,truth,composites)\n"+token)
    exec(compile(source,str(engine),"exec"),scope)
    home=ROOT.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="replay-ngc288-injections-",dir=home) as tmp:
        target=Path(tmp).resolve(strict=True)
        if target.parent!=home or not target.name.startswith("replay-ngc288-injections-"):
            raise ValueError("Unexpected temporary directory")
        report=target/"riscontro.json"
        scope["main"](report,fits,WCS,np)
        if json.loads(report.read_bytes())!=expected:
            raise ValueError("Existing recomposition did not reproduce")
    witnessed=[dict(root=row["root"],source=row["source"],donor=trial["donor"],
                    reference=trial["reference"],skyAnnulusPx=trial["skyAnnulusPx"])
               for row in expected["records"] for trial in row.get("trials",[]) if trial["status"]=="MEASURED"]
    if len(captured)!=len(witnessed) or len(witnessed)!=40:
        raise ValueError("Injection support differs")
    data=[dict(case,**measured) for case,measured in zip(witnessed,captured,strict=True)]
    summary={}
    for band in plan["locationBands"]:
        all_sites=[p for case in data for p in case["injectionSites"] if p["band"]==band]
        clean=[p for p in all_sites if p["baselineClean"]]
        levels={}
        for level in plan["contrastLevels"]:
            levels[level]={role:dict(recovered=sum(p["recovered"][level][role] for p in clean),
                                    recoveredAndReference=sum(p["recovered"][level][role] and p["recovered"][level]["reference"] for p in clean))
                           for role in ("direct","gaia","wing","reference")}
        summary[band]=dict(totalSites=len(all_sites),cleanSites=len(clean),excludedBaselineSites=len(all_sites)-len(clean),
                           recovery=levels)
    result=dict(schema=plan["schema"],planSha256=PLAN,priorReproduced=True,caseCount=len(witnessed),
                records=data,endpointStatuses=dict(Counter(r["status"] for r in data)),summary=summary,
                injectsIntoAlreadyRecomposedImages=True,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
