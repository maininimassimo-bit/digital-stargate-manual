"""Evaluate a reference-blind robust blend choice in NGC 288."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

PIN="76c46258f100f36f1f60acdcb90517d16bb62fb8ae64323b94188c7ce705796a"
DRIVER_PIN="16d153a8cff87f738424c3cb20857c5d56a0221adc1fa9e177cdbe9c8828978f"
DRIVER="BKL046-NGC288-Raccordo-Residui-Misurati-20261207"

def checked(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(base, protocol):
    experiment=json.loads(checked(protocol,PIN))
    archive=base/DRIVER
    previous=json.loads(checked(archive/"riscontro.json",experiment["empiricalResultSha256"]))
    old_protocol=archive/"protocollo.json"
    checked(old_protocol,experiment["empiricalProtocolSha256"])
    source=checked(archive/"verifica.py",DRIVER_PIN).decode("ascii")
    hook='        diagnostics.append(trial)'
    if source.count(hook)!=1:
        raise ValueError("Pinned evaluation interface changed")
    trials=[]

    def audit(long, donor, ref, geometry, trail, plan, method, ring, y, x, np, nominal, offset_sets):
        item=dict(nominalStatus=nominal["status"],scenarios={})
        trials.append(item)
        if nominal["decision"]["status"]!="SELECTED":
            return
        nominal_choice=nominal["decision"]["choice"]
        identity,sets=offset_sets[tuple(map(tuple,donor["coeff"].tolist()))]
        item.update(nominalChoice=nominal_choice,donorChip=identity[1])
        a,b,truth=(p["stamp"] for p in (long,donor,ref))
        sky=ring & a["good"] & b["good"]
        short=np.where(b["good"],b["pixels"]-np.median(b["pixels"][sky]),np.nan)
        direct=np.where((a["good"]|trail)&a["valid"],a["pixels"]-np.median(a["pixels"][sky]),np.nan)
        aperture=np.hypot(y,x)<=plan["apertureRadiusPx"]
        sy,sx=np.nonzero(trail)
        dist=np.min(np.hypot(y[...,None]-(sy-30),x[...,None]-(sx-30)),axis=2)
        weights={"direct":np.zeros_like(dist)}
        for width in experiment["widthsPixel"]:
            weights[str(width)]=trail.astype(float) if width==0 else .5*(1+np.cos(np.pi*np.minimum(dist/width,1.)))
        dx0,dy0=geometry[0]
        def coverage(mask):
            return mask.sum()>=plan["minApertureSupport"]*aperture.sum() and np.all(mask[trail])
        for family,vectors in sets.items():
            support=aperture&np.isfinite(direct)
            shifted=[]
            for _,(dx,dy) in [("nominal",[0.,0.]),*vectors]:
                image=method["shifted"](short,dy0+dy-y,dx0+dx-x,y,x,np)
                support&=np.isfinite(image)
                shifted.append(image)
            panel=dict(donorCommonPixels=int(support.sum()),testedVectors=len(vectors))
            item["scenarios"][family]=panel
            if not coverage(support):
                panel["status"]="DONOR_COMMON_SUPPORT_INSUFFICIENT"
                continue
            direct_flux=float(direct[support].sum())
            if direct_flux<=0:
                panel["status"]="NONPOSITIVE_DIRECT"
                continue

            def compose(width,frame):
                weight=weights[width]
                return np.where(weight>0,(1-weight)*direct+weight*frame,direct)

            changes={}
            robust=experiment["fallback"]
            for width in map(str,experiment["widthsPixel"]):
                changes[width]=max(abs(100*(compose(width,frame)[support].sum()/direct_flux-1)) for frame in shifted)
                if changes[width]<=experiment["fluxChangeLimitPct"]:
                    robust=width
            panel.update(robustChoice=robust,worstChangeFromDirectPct={key:float(value) for key,value in changes.items()})
            if nominal["status"]!="MEASURED":
                panel["status"]="NOMINAL_REFERENCE_NOT_MEASURED"
                continue
            ref_sky=ring&a["good"]&truth["good"]
            ref_rate=np.where(truth["good"],truth["pixels"]-np.median(truth["pixels"][ref_sky]),np.nan)
            rx,ry=geometry[1]
            expected=method["shifted"](ref_rate,ry-y,rx-x,y,x,np)
            visible=support&np.isfinite(expected)
            if not coverage(visible):
                panel["status"]="REFERENCE_COMMON_SUPPORT_INSUFFICIENT"
                continue
            ref_flux=float(expected[visible].sum())
            if ref_flux<=0:
                panel["status"]="NONPOSITIVE_REFERENCE"
                continue
            pairs=((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1]))
            links=[(q,r,(trail[q]!=trail[r])&visible[q]&visible[r]) for q,r in pairs]
            def score(frame):
                residual=frame-expected
                delta=np.concatenate([(residual[q]-residual[r])[take] for q,r,take in links])
                if not len(delta):
                    raise ValueError("Missing mask edges")
                return float(abs(100*(frame[visible].sum()/ref_flux-1))),float(np.sqrt(np.mean(delta**2)))
            panel.update(status="MEASURED",commonPixels=int(visible.sum()),results={})
            for name,width in (("direct","direct"),("fixedThree","3"),("nominalSelected",nominal_choice),
                               ("robustSelected",robust)):
                metrics=[score(compose(width,frame)) for frame in shifted]
                panel["results"][name]=dict(nominalAbsFluxErrorPct=metrics[0][0],
                    worstAbsFluxErrorPct=max(err for err,_ in metrics),nominalBoundaryRms=metrics[0][1],
                    worstBoundaryRms=max(edge for _,edge in metrics))

    scope=dict(__name__="frozen_empirical_recomposition",robust_audit=audit)
    invocation=("        robust_audit(long, donor, ref, geometry, trail, plan, method, ring, y, x, np, "
                "nominal, offset_sets)\n")
    exec(compile(source.replace(hook,hook+"\n"+invocation.rstrip("\n")),"frozen-empirical-driver","exec"),scope)
    actual=scope["main"](base,old_protocol)
    if json.loads(json.dumps(actual))!=previous or len(trials)!=len(previous["trials"]):
        raise ValueError("Original empirical replay did not reproduce")
    for item,old in zip(trials,previous["trials"],strict=True):
        item.update({key:old[key] for key in ("root","source","donor","reference","skyAnnulusPx")})
        if item["nominalStatus"]!=old["nominalStatus"]:
            raise ValueError("Changed baseline trial roster")

    np=sys.modules["numpy"]
    summary={}
    threshold=experiment["photometricLimitAbsPct"]
    for family in previous["summary"]:
        panels=[row["scenarios"][family] for row in trials if family in row["scenarios"]]
        measured=[panel for panel in panels if panel["status"]=="MEASURED"]
        if len(measured)!=previous["summary"][family]["measuredCases"]:
            raise ValueError("Changed external evaluation support")
        models={}
        for name in ("direct","fixedThree","nominalSelected","robustSelected"):
            values=[p["results"][name] for p in measured]
            models[name]=dict(casesWithinFivePctForAllShifts=sum(x["worstAbsFluxErrorPct"]<=threshold for x in values),
                medianWorstAbsFluxErrorPct=float(np.median([x["worstAbsFluxErrorPct"] for x in values])),
                medianWorstBoundaryRms=float(np.median([x["worstBoundaryRms"] for x in values])))
        choices=[p["robustChoice"] for p in panels if "robustChoice" in p]
        summary[family]=dict(donorOnlySelections=len(choices),donorOnlyChoices=dict(Counter(choices)),
            statuses=dict(Counter(p["status"] for p in panels)),measuredCases=len(measured),
            measuredRobustChoices=dict(Counter(p["robustChoice"] for p in measured)),models=models)
    return dict(schema="BKL046_NGC288_DONOR_ONLY_ROBUST_SELECTION_RESULT_V1",protocolSha256=PIN,
                empiricalReplayReproduced=True,summary=summary,trials=trials,scientificClosures=0,nativeExecutions=0)

if __name__=="__main__":
    base,protocol,out=map(Path,sys.argv[1:])
    report=main(base,protocol)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
