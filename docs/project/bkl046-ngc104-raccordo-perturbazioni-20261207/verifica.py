"""Perturb the donor registration of the qualified NGC 104 saturation benchmark."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

PIN="2074042918287cc713680a7fa2eb76e1b6e9594d41da9345741f4de591db1094"
SOURCE="BKL046-NGC104-Ricomposizione-Reale-20261207"

def checked(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def main(base, protocol):
    experiment=json.loads(checked(protocol,PIN))
    code=base/SOURCE/"misura.py"
    checked(code,experiment["priorCodeSha256"])
    previous=json.loads(checked(base/SOURCE/"riscontro.json",experiment["priorReportSha256"]))
    runner=runpy.run_path(str(code))["main"]
    original=runner.__globals__["evaluate"]
    shifted=runner.__globals__["shifted"]
    radius=runner.__globals__["RADIUS"]
    sys.path.insert(0,str(base/"BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.io import fits
    import numpy as np

    diagnostics=[]
    def audit(long,donor,reference,trail,plan,y,x,np,ring):
        nominal=original(long,donor,reference,trail,plan,y,x,np,ring)
        case=dict(nominalStatus=nominal["status"],bands=[])
        diagnostics.append(case)
        if nominal["status"]!="MEASURED":
            return nominal
        sky=ring&long["good"]&donor["good"]&reference["good"]
        short,ref=[np.where(p["good"],p["pixels"]-np.median(p["pixels"][sky]),np.nan)
                   for p in (donor,reference)]
        direct=np.where((long["good"]|trail)&long["valid"],long["pixels"]-np.median(long["pixels"][sky]),np.nan)
        src,ref_fit=nominal["donorAlignment"],nominal["referenceAlignment"]
        expected=shifted(ref,ref_fit["dy"],ref_fit["dx"],y,x,np)
        aperture=np.hypot(y,x)<=plan["apertureRadiusPx"]
        yy,xx=np.nonzero(trail)
        distance=np.min(np.hypot(y[...,None]-(yy-radius),x[...,None]-(xx-radius)),axis=2)
        for amplitude in experiment["radiusBands"]:
            offsets=[[0.,0.],[amplitude,0.],[-amplitude,0.],[0.,amplitude],[0.,-amplitude]]
            values=[shifted(short,src["dy"]+dy,src["dx"]+dx,y,x,np) for dx,dy in offsets]
            valid=aperture&np.isfinite(direct)&np.isfinite(expected)&np.logical_and.reduce([np.isfinite(v) for v in values])
            details=dict(perturbationPx=amplitude,commonPixels=int(valid.sum()),
                         coverage=float(valid.sum()/aperture.sum()))
            case["bands"].append(details)
            if details["coverage"]<plan["minApertureSupport"] or not np.all(valid[trail]):
                details["status"]="COMMON_SUPPORT_INSUFFICIENT"
                continue
            total=float(expected[valid].sum())
            if total<=0:
                raise ValueError("Nonpositive fixed reference")
            pairs=((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1]))
            links=[(a,b,(trail[a]!=trail[b])&valid[a]&valid[b]) for a,b in pairs]
            def score(candidate):
                residual=candidate-expected
                delta=np.concatenate([(residual[a]-residual[b])[keep] for a,b,keep in links])
                if not len(delta):
                    raise ValueError("No mask edges on comparison support")
                error=float(100*(candidate[valid].sum()/total-1))
                return dict(fluxErrorPct=error,withinReferenceTolerance=abs(error)<=plan["referenceFluxTolerancePct"],
                            boundaryRms=float(np.sqrt(np.mean(delta**2))))
            details.update(status="MEASURED",direct=score(direct),shifts=[])
            for offset,aligned in zip(offsets,values,strict=True):
                metrics={}
                for width in experiment["comparisonWidthsPixel"]:
                    weight=trail.astype(float) if width==0 else .5*(1+np.cos(np.pi*np.minimum(distance/width,1.)))
                    metrics[str(width)]=score(np.where(weight>0,(1-weight)*direct+weight*aligned,direct))
                details["shifts"].append(dict(shift=offset,metrics=metrics))
        return nominal

    runner.__globals__["evaluate"]=audit
    with TemporaryDirectory() as work:
        result=Path(work)/"replay.json"
        runner(result,fits,np)
        actual=json.loads(result.read_bytes())
    original_trials=[r for r in actual["records"] if "donor" in r]
    if actual!=previous or len(original_trials)!=len(diagnostics):
        raise ValueError("Original NGC 104 protocol did not reproduce")
    for record,old in zip(diagnostics,original_trials,strict=True):
        record.update(mode=old["mode"],long=old["long"],donor=old["donor"],
                      reference=old["reference"],skyAnnulusPx=old["skyAnnulusPx"])
    summary=[]
    for amplitude in experiment["radiusBands"]:
        tests=[band for row in diagnostics for band in row["bands"] if band["perturbationPx"]==amplitude]
        measured=[test for test in tests if test["status"]=="MEASURED"]
        item=dict(amplitudePx=amplitude,nominalCases=len(tests),commonSupportCases=len(measured))
        if measured:
            for width in experiment["comparisonWidthsPixel"]:
                nominal=[row["shifts"][0]["metrics"][str(width)] for row in measured]
                stressed=[shift["metrics"][str(width)] for row in measured for shift in row["shifts"][1:]]
                item[str(width)]=dict(
                    nominalBoundaryRmsRange=[min(m["boundaryRms"] for m in nominal),max(m["boundaryRms"] for m in nominal)],
                    stressedBoundaryRmsRange=[min(m["boundaryRms"] for m in stressed),max(m["boundaryRms"] for m in stressed)],
                    stressedAbsFluxErrorRange=[min(abs(m["fluxErrorPct"]) for m in stressed),max(abs(m["fluxErrorPct"]) for m in stressed)],
                    stressedWithinTolerance=sum(m["withinReferenceTolerance"] for m in stressed),stressedCases=len(stressed))
        summary.append(item)
    return dict(schema="BKL046_NGC104_DONOR_SHIFT_RESULT_V1",protocolSha256=PIN,baselineReproduced=True,
                baselineStatuses=dict(Counter(r["nominalStatus"] for r in diagnostics)),summary=summary,
                trials=diagnostics,sourceCount=1,scientificClosures=0,nativeExecutions=0)

if __name__=="__main__":
    base,protocol,out=map(Path,sys.argv[1:])
    report=main(base,protocol)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2,allow_nan=False)
        stream.write("\n")
