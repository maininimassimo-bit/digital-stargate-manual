"""Compare retained ACS charge and guide recomposition against a held-out short exposure."""
from contextlib import ExitStack
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"BKL046-NGC104-recupero-carica-validazione-v1"
PLAN="5bb2b1650a81fefc8c0c177153cae478ff4a4f3daf4a4704259e2b45904ce105"
RADIUS=30
ALLOWED=(0,64)


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(content):
    return sha256(content).hexdigest()


def read(path,sha):
    value=path.read_bytes()
    need(digest(value)==sha,f"Pinned input changed: {path.name}")
    return value


def file_pin(path,sha):
    with path.open("rb") as stream:
        need(file_digest(stream,"sha256").hexdigest()==sha,f"FITS file differs: {path.name}")


def stamp(h,center,meta,loader,pam,np):
    x,y=center
    sci,dq,err=loader(h,meta)
    cut=np.s_[y-RADIUS:y+RADIUS+1,x-RADIUS:x+RADIUS+1]
    values=sci.section[cut].astype(float)
    flag=dq.section[cut]
    uncertainty=err.section[cut].astype(float)
    local_pam=pam[cut]
    need(values.shape==flag.shape==uncertainty.shape==local_pam.shape==(61,61)
         and np.all(np.isfinite(local_pam)&(local_pam>0)),"Detector stamp or PAM differs")
    valid=np.isfinite(values)&np.isfinite(uncertainty)&(uncertainty>0)
    return dict(pixels=values*local_pam/meta["exptime"],dq=flag,valid=valid,
                good=valid&np.isin(flag,ALLOWED))


def shifted(values,dy,dx,y,x,np):
    """Shift the donor on the fixed integer center grid, requiring all contributing pixels."""
    sx=x+RADIUS+dx
    sy=y+RADIUS+dy
    inside=(sx>=0)&(sx<=2*RADIUS)&(sy>=0)&(sy<=2*RADIUS)
    ix=np.clip(np.floor(sx).astype(int),0,2*RADIUS-1)
    iy=np.clip(np.floor(sy).astype(int),0,2*RADIUS-1)
    ax=sx-ix
    ay=sy-iy
    output=np.zeros_like(values)
    good=inside.copy()
    for weight,pixels in (((1-ax)*(1-ay),values[iy,ix]),(ax*(1-ay),values[iy,ix+1]),
                          ((1-ax)*ay,values[iy+1,ix]),(ax*ay,values[iy+1,ix+1])):
        use=weight>0
        good &= ~use|np.isfinite(pixels)
        output+=weight*np.where(use&np.isfinite(pixels),pixels,0.)
    return np.where(good,output,np.nan)


def choose_shift(long,short,wing,plan,y,x,np):
    tried=[]
    for dy in plan["shiftGridPx"]:
        for dx in plan["shiftGridPx"]:
            aligned=shifted(short,dy,dx,y,x,np)
            common=wing&np.isfinite(aligned)
            if common.sum()<max(plan["minimumWingPixels"],plan["minimumWingSupportFraction"]*wing.sum()):
                continue
            delta=aligned[common]-long[common]
            rms=float(np.sqrt(np.mean(delta**2)))
            tried.append((rms,abs(dx)+abs(dy),dy,dx,int(common.sum()),aligned))
    if not tried:
        return None
    rms,_,dy,dx,n,values=min(tried,key=lambda item:item[:4])
    return dict(wingRmsElectronsPerSecond=rms,dy=dy,dx=dx,cells=n,values=values)


def trail_mask(pose,np):
    saturated=(pose["dq"]&256)!=0
    y,x=np.mgrid[-RADIUS:RADIUS+1,-RADIUS:RADIUS+1]
    core=saturated&(np.hypot(y,x)<=3.)
    seed=np.argwhere(core)
    need(bool(seed.size),"No full-well component at core")
    trail=np.zeros_like(saturated)
    stack=[tuple(seed[0])]
    while stack:
        row,col=stack.pop()
        if trail[row,col] or not saturated[row,col]:
            continue
        trail[row,col]=True
        for yy in range(max(row-1,0),min(row+2,trail.shape[0])):
            for xx in range(max(col-1,0),min(col+2,trail.shape[1])):
                if not trail[yy,xx] and saturated[yy,xx]:
                    stack.append((yy,xx))
    need(np.all(trail[core]),"Saturated component at core not unique")
    return trail


def evaluate(long,donor,reference,trail,plan,y,x,np,ring):
    required=np.hypot(y,x)<=plan["apertureRadiusPx"]
    yy,xx=np.nonzero(trail)
    distance=np.min(np.hypot(y[...,None]-(yy-RADIUS),x[...,None]-(xx-RADIUS)),axis=2)
    wing=long["good"]&(np.hypot(y,x)>=plan["wingAnnulusPx"][0])&(
        np.hypot(y,x)<=plan["wingAnnulusPx"][1])&(distance>plan["wingMinimumDistanceToTrailPx"])
    sky=ring&long["good"]&donor["good"]&reference["good"]
    if sky.sum()<plan["minimumSkyPixels"]:
        return dict(status="SKY_SUPPORT_INSUFFICIENT",skyPixels=int(sky.sum()))
    frames=[np.where(p["good"],p["pixels"]-np.median(p["pixels"][sky]),np.nan)
            for p in (long,donor,reference)]
    long_valid=(long["good"]|trail)&long["valid"]
    long_rate=np.where(long_valid,long["pixels"]-np.median(long["pixels"][sky]),np.nan)
    f=choose_shift(frames[0],frames[1],wing,plan,y,x,np)
    g=choose_shift(frames[0],frames[2],wing,plan,y,x,np)
    if f is None or g is None:
        return dict(status="WING_ALIGNMENT_UNAVAILABLE",wingPixels=int(wing.sum()))
    aligned=f.pop("values")
    truth=g.pop("values")
    valid=required&np.isfinite(long_rate)&np.isfinite(aligned)&np.isfinite(truth)
    base=dict(coverage=float(valid.sum()/required.sum()),aperturePixels=int(valid.sum()),
              skyPixels=int(sky.sum()),donorAlignment=f,referenceAlignment=g,trailPixels=int(trail.sum()))
    if base["coverage"]<plan["minApertureSupport"] or not np.all(valid[trail]):
        return dict(base,status="RECOMPOSITION_SUPPORT_INSUFFICIENT")
    expected=float(truth[valid].sum())
    need(expected>0,"Held-out reference aperture rate is nonpositive")
    baseline=float(long_rate[valid].sum())
    # Compare gradients across the exact saturation boundary on the same aperture support.
    pairs=((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1]))
    links=[(a,b,(trail[a]!=trail[b])&valid[a]&valid[b]) for a,b in pairs]
    def gradient(image):
        residual=image-truth
        samples=np.concatenate([(residual[a]-residual[b])[hit] for a,b,hit in links])
        need(samples.size>0,"No measurable boundary links")
        return float(np.sqrt(np.mean(samples**2))),int(samples.size)
    base_rms,edge_count=gradient(long_rate)
    variants=[]
    for width in plan["transitionWidthsPx"]:
        weight=trail.astype(float) if width==0 else .5*(1+np.cos(np.pi*np.minimum(distance/width,1.)))
        composite=np.where(weight>0,(1-weight)*long_rate+weight*aligned,long_rate)
        rate=float(composite[valid].sum())
        error=100.*(rate/expected-1)
        rms,_=gradient(composite)
        variants.append(dict(widthPx=width,chosenPixels=int(((weight>0)&valid).sum()),apertureRate=rate,
                             fluxErrorPct=error,withinReferenceTolerance=abs(error)<=plan["referenceFluxTolerancePct"],
                             boundaryGradientRmsElectronsPerSecond=rms))
    baseline_error=100*(baseline/expected-1)
    return dict(base,status="MEASURED",heldOutRate=expected,directChargeRate=baseline,
                directChargeErrorPct=baseline_error,
                directChargeWithinTolerance=abs(baseline_error)<=plan["referenceFluxTolerancePct"],
                directChargeBoundaryRmsElectronsPerSecond=base_rms,boundaryEdges=edge_count,variants=variants)


def main(output,fits,np):
    plan=json.loads(read(HERE/"protocollo.json",PLAN))
    previous=json.loads(read(BASE/"protocollo.json",plan["sourceProtocolSha256"]))
    evidence=json.loads(read(BASE/"riscontro.json",plan["sourceResultSha256"]))
    read(BASE/"verifica.py",plan["sourceDetectorLoaderSha256"])
    loader=runpy.run_path(str(BASE/"verifica.py"))["load_detector"]
    centers=json.loads(read(BASE/"centri.json",previous["pins"]["centri.json"]))["centersXY"]
    file_pin(BASE/"wfc1_newpam.fits",previous["pins"]["wfc1_newpam.fits"])
    pam=fits.getdata(BASE/"wfc1_newpam.fits")
    y,x=np.mgrid[-RADIUS:RADIUS+1,-RADIUS:RADIUS+1]
    radius=np.hypot(y,x)
    result=[]
    for mode in ("flt","flc"):
        details=evidence["results"][mode]
        links=details["astrometricLinks"]
        need(len({row["gaiaDR3"] for row in links})==1 and links[0]["gaiaDR3"] is not None,"Source identity disagrees")
        metadata=[row for row in previous["inputs"] if row["mode"]==mode]
        need([row["exptime"] for row in metadata]==[150,150,40,40],"Exposure times differ")
        stamps=[]
        with ExitStack() as stack:
            for meta,center in zip(metadata,centers,strict=True):
                path=BASE/meta["file"]
                file_pin(path,meta["sha256"])
                stamps.append(stamp(stack.enter_context(fits.open(path,memmap=False)),center,meta,loader,pam,np))
        for index,parent in enumerate(details["longMeasurements"]):
            explicit=dict(mode=mode,long=metadata[index]["file"],previousStatus=parent["status"])
            if parent["status"]!="MEASURED":
                result.append(dict(explicit,status="PREVIOUS_SUPPORT_SCREEN_FAILED"))
                continue
            long=stamps[index]
            trail=trail_mask(long,np)
            need(int(trail.sum())==parent["trailPixels"] and not np.any((long["dq"][trail]&2048)!=0),
                 "Full-well component differs or contains ADC-clipped pixels")
            for donor,reference in ((2,3),(3,2)):
                for lo,hi in plan["skyAnnuliPx"]:
                    row=evaluate(long,stamps[donor],stamps[reference],trail,plan,y,x,np,
                                 (radius>=lo)&(radius<=hi))
                    result.append(dict(explicit,donor=metadata[donor]["file"],reference=metadata[reference]["file"],
                                       skyAnnulusPx=[lo,hi],**row))
    report=dict(schema="BKL046_ACS_NGC104_NATIVE_SATURATION_RECOMPOSITION_OFFLINE_REPORT_V1",
                protocolSha256=PLAN,records=result,sourceCount=1,usesActualSaturatedLongExposure=True,
                apertureReusesSourceAcrossRepresentations=True,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,indent=2,allow_nan=False)
        writer.write("\n")


if __name__=="__main__":
    sys.path.insert(0,str(HERE.parent/"BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.io import fits
    import numpy as np
    main(Path(sys.argv[1]),fits,np)
