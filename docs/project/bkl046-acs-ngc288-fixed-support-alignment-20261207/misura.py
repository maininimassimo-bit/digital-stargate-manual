"""Compare narrow and wide shift fits on a fixed wing and aperture support."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
TRANSFER=BASE/"BKL046-NGC288-Ricomposizione-Reale-20261207"
TRANSFER_METHOD="56131bf17a01ddcd989a7a39426bd0b96a2b37a385503d2abcf42d7c78662d77"
TRANSFER_RESULT="d574b3b2a4a3b65c8f91d53861484370027698bb71e4dfd17a6c1d2a431d9db3"
MAX_SHIFT=2
NARROW=1
COSINE_WIDTH=3


def need(ok,message):
    if not ok:
        raise ValueError(message)


def verify(path,sha):
    value=path.read_bytes()
    need(sha256(value).hexdigest()==sha,f"Input changed: {path.name}")
    return value


def sample(image,y,x,dy,dx,np):
    sy=y+30+dy
    sx=x+30+dx
    iy=np.floor(sy).astype(int)
    ix=np.floor(sx).astype(int)
    ay=sy-iy
    ax=sx-ix
    mixed=np.zeros_like(sx,dtype=float)
    for weight,values in (((1-ay)*(1-ax),image[iy,ix]),((1-ay)*ax,image[iy,ix+1]),
                          (ay*(1-ax),image[iy+1,ix]),(ay*ax,image[iy+1,ix+1])):
        mixed+=weight*np.where(weight>0,values,0.)
    return mixed


def choose_grid(long,short,y,x,np):
    target=long[y+30,x+30]
    candidates=[]
    step=np.arange(-MAX_SHIFT,MAX_SHIFT+.125,.25)
    for dy in step:
        for dx in step:
            values=sample(short,y,x,dy,dx,np)
            need(np.isfinite(values).all(),"Fixed alignment support differs")
            rms=float(np.sqrt(np.mean((values-target)**2)))
            candidates.append((rms,abs(dy)+abs(dx),float(dy),float(dx)))
    narrow=min(row for row in candidates if max(abs(row[2]),abs(row[3]))<=NARROW)
    return dict(narrow=narrow,wide=min(candidates))


def compare(long,donor,reference,trail,plan,method,ring,y,x,np):
    rr=np.hypot(y,x)
    yy,xx=np.nonzero(trail)
    d=np.min(np.hypot(y[...,None]-(yy-30),x[...,None]-(xx-30)),axis=2)
    wing=long["good"]&(rr>=plan["wingAnnulusPx"][0])&(rr<=plan["wingAnnulusPx"][1])&(
        d>plan["wingMinimumDistanceToTrailPx"])
    sky=ring&long["good"]&donor["good"]&reference["good"]
    if sky.sum()<plan["minimumSkyPixels"]:
        return dict(status="SKY_SUPPORT_INSUFFICIENT")
    long_rate=np.where((long["good"]|trail)&long["valid"],long["pixels"]-np.median(long["pixels"][sky]),np.nan)
    short_rates=[np.where(p["good"],p["pixels"]-np.median(p["pixels"][sky]),np.nan) for p in (donor,reference)]
    offsets=range(-MAX_SHIFT,MAX_SHIFT+1)
    fixed=wing.copy()
    for plane in short_rates:
        is_good=np.isfinite(plane)
        for ey in offsets:
            for ex in offsets:
                fixed &= np.roll(is_good,(-ey,-ex),axis=(0,1))
    cells=int(fixed.sum())
    if cells<max(plan["minimumWingPixels"],plan["minimumWingSupportFraction"]*wing.sum()):
        return dict(status="FIXED_WING_SUPPORT_INSUFFICIENT",fixedWingPixels=cells,nominalWingPixels=int(wing.sum()))
    fy,fx=np.nonzero(fixed)
    fits=[choose_grid(long_rate,short,fy-30,fx-30,np) for short in short_rates]
    aligned={}
    for mode in ("narrow","wide"):
        aligned[mode]=[method["shifted"](short,fit[mode][2],fit[mode][3],y,x,np)
                       for short,fit in zip(short_rates,fits,strict=True)]
    aperture=rr<=plan["apertureRadiusPx"]
    valid=aperture&np.isfinite(long_rate)
    for pair in aligned.values():
        for variant in pair:
            valid &= np.isfinite(variant)
    detail=dict(fixedWingPixels=cells,nominalWingPixels=int(wing.sum()),
                fixedAperturePixels=int(valid.sum()),coverage=float(valid.sum()/aperture.sum()),
                shifts={mode:[dict(dy=fit[mode][2],dx=fit[mode][3],wingRms=fit[mode][0]) for fit in fits]
                        for mode in aligned})
    if detail["coverage"]<plan["minApertureSupport"] or not np.all(valid[trail]):
        return dict(detail,status="FIXED_APERTURE_SUPPORT_INSUFFICIENT")
    weight=.5*(1+np.cos(np.pi*np.minimum(d/COSINE_WIDTH,1)))
    base=float(long_rate[valid].sum())
    pairs=((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1]))
    links=[(a,b,(trail[a]!=trail[b])&valid[a]&valid[b]) for a,b in pairs]
    metrics={}
    for mode,(guide,truth) in aligned.items():
        ref=float(truth[valid].sum())
        need(ref>0,"Reference flux is nonpositive")
        recomposed=np.where(weight>0,(1-weight)*long_rate+weight*guide,long_rate)
        def boundary(image):
            residual=image-truth
            edges=np.concatenate([(residual[a]-residual[b])[selection] for a,b,selection in links])
            need(edges.size>0,"No measurement boundary")
            return float(np.sqrt(np.mean(edges**2)))
        actual=float(recomposed[valid].sum())
        metrics[mode]=dict(directErrorPct=100*(base/ref-1),recompositionErrorPct=100*(actual/ref-1),
                           directBoundaryRms=boundary(long_rate),recompositionBoundaryRms=boundary(recomposed),
                           directRate=base,recomposedRate=actual,heldOutRate=ref)
    return dict(detail,status="MEASURED",comparison=metrics)


def summary(rows,np):
    counts=Counter(r["status"] for case in rows for r in case.get("trials",[]))
    measured=[r for case in rows for r in case.get("trials",[]) if r["status"]=="MEASURED"]
    comparisons={}
    for mode in ("narrow","wide"):
        group=[r["comparison"][mode] for r in measured]
        if group:
            comparisons[mode]=dict(directWithin5=sum(abs(r["directErrorPct"])<=5 for r in group),
                                   recomposedWithin5=sum(abs(r["recompositionErrorPct"])<=5 for r in group),
                                   directMedianAbsFluxError=float(np.median([abs(r["directErrorPct"]) for r in group])),
                                   recomposedMedianAbsFluxError=float(np.median([abs(r["recompositionErrorPct"]) for r in group])),
                                   directMedianBoundaryRms=float(np.median([r["directBoundaryRms"] for r in group])),
                                   recomposedMedianBoundaryRms=float(np.median([r["recompositionBoundaryRms"] for r in group])),
                                   gridEdgeTrials=sum(any(max(abs(s["dx"]),abs(s["dy"]))==
                                                          (NARROW if mode=="narrow" else MAX_SHIFT)
                                                          for s in r["shifts"][mode]) for r in measured))
    return dict(trialStatusCounts=dict(counts),pairedVariants=comparisons,
                widerFitActuallyUsesNewOffsets=sum(any(max(abs(s["dx"]),abs(s["dy"]))>NARROW
                                                      for s in r["shifts"]["wide"]) for r in measured))


def main(output,fits,np):
    verify(TRANSFER/"misura.py",TRANSFER_METHOD)
    history=json.loads(verify(TRANSFER/"riscontro.json",TRANSFER_RESULT))
    transfer=runpy.run_path(str(TRANSFER/"misura.py"))
    pins=transfer["PINS"]
    long,short,base=(transfer[k] for k in ("LONG","SHORT","RECOMPOSE"))
    read=transfer["read"]
    plan=json.loads(read(base/"protocollo.json",pins["ngc104Plan"]))
    read(base/"misura.py",pins["ngc104Method"])
    method=runpy.run_path(str(base/"misura.py"))
    parent=json.loads(read(long/"protocollo.json",pins["longPlan"]))
    original=json.loads(read(long/"riscontro.json",pins["longResult"]))
    roster=json.loads(read(long/"manifest.json",pins["longManifest"]))
    short_plan=json.loads(read(short/"protocollo.json",pins["shortPlan"]))
    pos=json.loads(read(short/"posizioni.json",pins["shortPositions"]))
    photometry=json.loads(read(short/"riscontro.json",pins["shortResult"]))
    need(len(history["cases"])==64 and len(original["exposures"])==len(roster)==8,"Parent scope differs")
    selection=sorted(original["sourceSummary"])
    pam={}
    for chip in (1,2):
        name=f"wfc{chip}_newpam.fits"
        transfer["file_pin"](long/name,parent["pins"][name])
        pam[chip]=fits.getdata(long/name)
    refs=transfer["shorter"](photometry,pos,selection,short_plan,pam,method,fits,np)
    y,x=np.mgrid[-30:31,-30:31]
    radius=np.hypot(y,x)
    rows=[]
    for spec,previous in zip(roster,original["exposures"],strict=True):
        need(spec["root"]==previous["root"],"Exposure mismatch")
        path=long/spec["name"]
        transfer["file_pin"](path,spec["sha256"])
        with fits.open(path,memmap=False) as ff:
            for source in selection:
                old=previous["results"][source]
                row=dict(root=spec["root"],source=source,previousStatus=old["status"])
                if old["status"]!="MEASURED":
                    rows.append(dict(row,status="PREVIOUS_SUPPORT_SCREEN_FAILED"))
                    continue
                chip=old["chip"]
                stamp=method["stamp"](ff,old["centerXY"],dict(root=spec["root"],chip=chip,exptime=130),
                                      transfer["load"],pam[chip],np)
                trail=method["trail_mask"](stamp,np)
                need(int(trail.sum())==old["trailPixels"] and not np.any((stamp["dq"][trail]&2048)!=0),
                     "Full-well component differs or contains ADC-clipped pixels")
                trials=[]
                for donor,ref in ((0,1),(1,0)):
                    for lo,hi in plan["skyAnnuliPx"]:
                        found=compare(stamp,refs[source,donor],refs[source,ref],trail,plan,method,
                                      (radius>=lo)&(radius<=hi),y,x,np)
                        trials.append(dict(donor=transfer["ROOTS"][donor],reference=transfer["ROOTS"][ref],
                                           skyAnnulusPx=[lo,hi],**found))
                rows.append(dict(row,status="GRID_COMPARISON_ATTEMPTED",trials=trials))
    need(Counter(r["status"] for r in rows)=={"GRID_COMPARISON_ATTEMPTED":41,"PREVIOUS_SUPPORT_SCREEN_FAILED":23},
         "Parent denominator changed")
    result=dict(schema="BKL046_ACS_NGC288_FIXED_SUPPORT_SHIFT_RANGE_V1",parentReportSha256=TRANSFER_RESULT,
                parentMethodSha256=TRANSFER_METHOD,ascendingGridPx=[-MAX_SHIFT,MAX_SHIFT,.25],
                narrowGridPx=[-NARROW,NARROW,.25],testedRecompositionWidthPx=COSINE_WIDTH,
                inheritsSameSupportCriteria=True,sourceCount=len(selection),
                rawRecords=rows,summary=summary(rows,np),scienceIndependentObservationsAdded=0,
                nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    sys.path.insert(0,str(BASE/"BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.io import fits
    import numpy as np
    main(Path(sys.argv[1]),fits,np)
