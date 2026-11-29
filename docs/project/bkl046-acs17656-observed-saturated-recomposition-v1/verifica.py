"""Transfer short-exposure rates only across the observed detector-saturated trail."""
import hashlib
import json
from itertools import product
from pathlib import Path
import sys

root, runtime, observation, shared, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import astropy
from astropy.io import fits
import numpy as np


def checked(path, expected):
    with path.open("rb") as stream:
        got=hashlib.file_digest(stream,"sha256").hexdigest()
    if got!=expected:
        raise ValueError(f"Changed source {path.name}")
    return path


def frame(meta,center,pam,cap):
    path=checked(observation/meta["file"],meta["sha256"])
    with fits.open(path,memmap=False) as h:
        p=h[0].header
        if (p["PROPOSID"]!=17656 or p["CCDGAIN"]!=2 or p["EXPTIME"]!=meta["exptime"]
                or "F606W" not in (p["FILTER1"],p["FILTER2"]) or p["ROOTNAME"].lower()!=path.name[:9]):
            raise ValueError("Unexpected exposure identity")
        sci,= (x for x in h if x.name=="SCI" and x.header["CCDCHIP"]==1)
        if sci.header["BUNIT"]!="ELECTRONS":
            raise ValueError("Unexpected science unit")
        x,y=center
        if not (cap<=x<sci.shape[1]-cap and cap<=y<sci.shape[0]-cap):
            raise ValueError("Clipped stamp")
        ox,oy=(-int(sci.header[k]) for k in ("LTV1","LTV2"))
        window=np.s_[y-cap:y+cap+1,x-cap:x+cap+1]
        area=pam[y+oy-cap:y+oy+cap+1,x+ox-cap:x+ox+cap+1]
        if area.shape!=(2*cap+1,)*2 or np.any(area<=0) or not np.isfinite(area).all():
            raise ValueError("Invalid PAM slice")
        value=sci.section[window].astype(float)*area/meta["exptime"]
        flag=h["DQ",sci.ver].section[window].copy()
    return value,flag


def component(quality,cap,count):
    bits=(quality&256)!=0
    y,x=min(np.argwhere(bits),key=lambda p:(p[0]-cap)**2+(p[1]-cap)**2)
    queue=[(int(y),int(x))]
    found=set(queue)
    while queue:
        i,j=queue.pop()
        for a,b in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
            if (a,b) not in found and 0<=a<bits.shape[0] and 0<=b<bits.shape[1] and bits[a,b]:
                found.add((a,b))
                queue.append((a,b))
    ii,jj=np.array(sorted(found)).T
    if len(found)!=count or not np.isin(quality[ii,jj],[256,320]).all():
        raise ValueError("Unexpected local saturation component")
    mask=np.zeros_like(bits)
    mask[ii,jj]=True
    return mask


def edge_stats(error,mask,common):
    values=[]
    for a,b in ((np.s_[1:,:],np.s_[:-1,:]),(np.s_[:,1:],np.s_[:,:-1])):
        links=(mask[a]!=mask[b])&common[a]&common[b]
        values.append((error[a]-error[b])[links])
    diff=np.concatenate(values)
    if not len(diff):
        raise ValueError("Boundary unavailable")
    return dict(edges=len(diff),gradientRmsRate=float(np.sqrt(np.mean(diff**2))))


def evaluate(rates,footprint,mask,rr,xx,yy,recipe,deep,guide):
    reference=5-guide
    original, short, test=rates[deep],rates[guide],rates[reference]
    iy,ix=np.where(mask)
    cap=rr.shape[0]//2
    distance=np.min(np.hypot(yy[:,:,None]-(iy-cap),xx[:,:,None]-(ix-cap)),axis=2)
    expected=float(test[footprint].sum())
    if expected<=0:
        raise ValueError("Invalid held-out flux")
    out=[]
    for width in [None,*recipe["widths"]]:
        if width is None:
            v=original
        else:
            w=mask.astype(float) if width==0 else .5*(1+np.cos(np.pi*np.minimum(distance/width,1)))
            v=original+(short-original)*w
        delta=v-test
        out.append(dict(method="RECORDED_LONG" if width is None else f"WIDTH_{width}",
                        fluxErrorPct=100*float(delta[footprint].sum())/expected,
                        trailRmsRate=float(np.sqrt(np.mean(delta[mask]**2))),
                        **edge_stats(delta,mask,footprint)))
    return out


def main():
    raw=(root/"protocollo.json").read_bytes()
    cfg=json.loads(raw)
    if (astropy.__version__,np.__version__)!=("7.2.0","2.3.5"):
        raise ValueError("Runtime changed")
    previous=json.loads(checked(shared/"riscontro.json",cfg["pins"]["common"]).read_bytes())
    a=json.loads(checked(observation/"protocollo-jfdp02vfq.json",cfg["pins"]["primary"]).read_bytes())
    b=json.loads(checked(observation/"protocollo-jfdp02vdq.json",cfg["pins"]["replicate"]).read_bytes())
    meta=[a["inputs"][0],b["inputs"][0],*a["inputs"][1:]]
    if [r["exptime"] for r in meta]!=[150,150,40,40] or previous["originalCoverageAccepted"]:
        raise ValueError("Unexpected prior inputs or status")
    pam=fits.getdata(checked(observation/"wfc1_newpam.fits",a["pam"]["1"]))
    cap=cfg["sky"][1]
    yy,xx=np.mgrid[-cap:cap+1,-cap:cap+1]
    rr=np.hypot(xx,yy)
    aperture=rr<=cfg["radius"]
    samples=[frame(row,xy,pam,cap) for row,xy in zip(meta,previous["centersXY"],strict=True)]
    clean=[np.isin(q,[0,64])&np.isfinite(s) for s,q in samples]
    sky=np.logical_and.reduce(clean)&(rr>=cfg["sky"][0])&(rr<=cap)
    if sky.sum()<400:
        raise ValueError("Insufficient shared background")
    rates=[v-np.median(v[sky]) for v,q in samples]
    results=[]
    for deep in range(2):
        mask=component(samples[deep][1],cap,cfg["expectedComponentPixels"])
        keep=(clean[deep]|mask)&clean[2]&clean[3]&aperture
        n=int(keep.sum())
        if n!=cfg[("expectedPrimaryPixels","expectedReplicaPixels")[deep]] or not keep[mask].all():
            raise ValueError(f"Support changed {n}")
        full=n/int(aperture.sum())>=cfg["minimumCoverage"]
        trial=[dict(guide=meta[g]["file"],heldOut=meta[5-g]["file"],
                    measurements=evaluate(rates,keep,mask,rr,xx,yy,cfg,deep,g)) for g in (2,3)]
        results.append(dict(long=meta[deep]["file"],pixels=n,coverageAccepted=full,trailPixels=int(mask.sum()),
                            diagnostics=trial))
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema=cfg["schema"],protocolSha256=hashlib.sha256(raw).hexdigest(),results=results,
                       registration="frozen integer detector offsets",scientificClosures=0,nativeExecutions=0),
                  f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main()
