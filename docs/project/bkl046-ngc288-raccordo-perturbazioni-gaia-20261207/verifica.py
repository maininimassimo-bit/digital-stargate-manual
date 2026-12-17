"""Perturb only the donor-side Gaia transform on a fixed comparison support."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys

PIN = "c50a1ebf33b11235230ff434bf790afcdd88206d77114324d1fe03748ea0316b"
SOURCE = "BKL046-NGC288-Raccordo-Gaia-Guida-Sola-20261207"

def checked(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(base, protocol):
    experiment=json.loads(checked(protocol,PIN))
    source=base/SOURCE
    code=source/"valuta.py"
    checked(code,experiment["recompositionCodeSha256"])
    previous=json.loads(checked(source/"riscontro.json",experiment["recompositionReportSha256"]))
    runner=runpy.run_path(str(code))["main"]
    original=runner.__globals__["evaluate"]
    decision=runner.__globals__["decision"]
    offsets=experiment["donorShiftsXY"]
    if offsets[0]!=[0,0]:
        raise ValueError("Missing nominal control")
    diagnostics=[]

    def audit(long, donor, ref, geometry, trail, plan, method, ring, y, x, np):
        nominal=original(long,donor,ref,geometry,trail,plan,method,ring,y,x,np)
        trial=dict(nominalStatus=nominal["status"])
        diagnostics.append(trial)
        if nominal["status"]!="MEASURED":
            return nominal
        n=nominal["decision"]["choice"]
        trial["nominalChoice"]=n
        a,b,truth=(p["stamp"] for p in (long,donor,ref))
        sky=ring & a["good"] & b["good"]
        source_rate=np.where(b["good"],b["pixels"]-np.median(b["pixels"][sky]),np.nan)
        direct=np.where((a["good"]|trail)&a["valid"],a["pixels"]-np.median(a["pixels"][sky]),np.nan)
        reference_sky=ring & a["good"] & truth["good"]
        ref_rate=np.where(truth["good"],truth["pixels"]-np.median(truth["pixels"][reference_sky]),np.nan)
        rx,ry=geometry[1]
        expected=method["shifted"](ref_rate,ry-y,rx-x,y,x,np)
        dx0,dy0=geometry[0]
        aperture=np.hypot(y,x)<=plan["apertureRadiusPx"]
        visible=aperture&np.isfinite(direct)&np.isfinite(expected)
        shifted=[]
        choices=[]
        for dx,dy in offsets:
            moved=(dx0+dx,dy0+dy)
            values=method["shifted"](source_rate,moved[1]-y,moved[0]-x,y,x,np)
            visible&=np.isfinite(values)
            shifted.append(values)
            changed,_=decision(long,donor,moved,trail,aperture,plan,method,ring,y,x,np)
            choices.append(changed.get("choice",changed["status"]))
        trial.update(commonPixels=int(visible.sum()),choicesByShift=choices)
        if visible.sum()<plan["minApertureSupport"]*aperture.sum() or not np.all(visible[trail]):
            trial["status"]="PERTURBATION_COMMON_SUPPORT_INSUFFICIENT"
            return nominal

        ref_sum=float(expected[visible].sum())
        if ref_sum<=0:
            raise ValueError("Nonpositive fixed reference")
        sy,sx=np.nonzero(trail)
        dist=np.min(np.hypot(y[...,None]-(sy-30),x[...,None]-(sx-30)),axis=2)
        def weights(width):
            if width=="direct":
                return np.zeros_like(dist)
            if int(width)==0:
                return trail.astype(float)
            return .5*(1+np.cos(np.pi*np.minimum(dist/int(width),1.)))
        pairs=((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1]))
        links=[(q,r,(trail[q]!=trail[r]) & visible[q] & visible[r]) for q,r in pairs]
        def metrics(frame):
            residual=frame-expected
            gradients=np.concatenate([(residual[q]-residual[r])[take] for q,r,take in links])
            if not len(gradients):
                raise ValueError("No mask edges on common support")
            return dict(errorPct=float(100*(frame[visible].sum()/ref_sum-1)),
                        boundaryRms=float(np.sqrt(np.mean(gradients**2))))
        trial["status"]="MEASURED"
        trial["direct"]=metrics(direct)
        trial["tested"]=[]
        for offset,frame in zip(offsets,shifted,strict=True):
            outcomes={}
            for name,width in (("fixedThree","3"),("frozenSelected",n)):
                blend=weights(width)
                outcomes[name]=metrics(np.where(blend>0,(1-blend)*direct+blend*frame,direct))
            trial["tested"].append(dict(shift=offset,**outcomes))
        return nominal

    runner.__globals__["evaluate"]=audit
    reproduced=runner(base)
    if json.loads(json.dumps(reproduced))!=previous or len(diagnostics)!=164:
        raise ValueError("Original donor-only protocol did not reproduce")
    cursor=iter(diagnostics)
    for row in reproduced["records"]:
        for old in row.get("trials",[]):
            entry=next(cursor)
            entry.update(root=row["root"],source=row["source"],donor=old["donor"],reference=old["reference"],
                         skyAnnulusPx=old["skyAnnulusPx"])
    measured=[x for x in diagnostics if x.get("status")=="MEASURED"]
    np=sys.modules["numpy"]
    threshold=experiment["photometricLimitAbsPct"]
    summary=[]
    for i,offset in enumerate(offsets):
        row={"shift":offset,"choicesChangedVsNominal":sum(r["choicesByShift"][i]!=r["nominalChoice"] for r in measured)}
        for name in ("direct","fixedThree","frozenSelected"):
            values=[r["direct"] if name=="direct" else r["tested"][i][name] for r in measured]
            row[name]=dict(medianAbsoluteFluxErrorPct=float(np.median([abs(v["errorPct"]) for v in values])),
                          withinFivePct=sum(abs(v["errorPct"])<=threshold for v in values),
                          medianBoundaryRms=float(np.median([v["boundaryRms"] for v in values])))
        summary.append(row)
    return dict(schema="BKL046_NGC288_GAIA_DONOR_PERTURBATION_RESULT_V1",protocolSha256=PIN,baselineReproduced=True,
                nominalStatuses=dict(Counter(r["nominalStatus"] for r in diagnostics)),strictCommonSupport=len(measured),
                perturbationInsufficientSupport=sum(r.get("status")=="PERTURBATION_COMMON_SUPPORT_INSUFFICIENT" for r in diagnostics),
                summary=summary,records=diagnostics,scientificClosures=0,nativeExecutions=0)

if __name__=="__main__":
    base,protocol,out=map(Path,sys.argv[1:])
    report=main(base,protocol)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
