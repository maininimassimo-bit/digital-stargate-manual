import ast
import hashlib
import json
from pathlib import Path
import sys

root,runtime,observation,shared,parent,output=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import astropy
from astropy.io import fits
import numpy as np


def checked(path,pin):
    with path.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    if digest!=pin:
        raise ValueError(f"Changed {path.name}")
    return path


def interpolator(v,valid,xx,yy,dx,dy):
    x=xx+dx+(v.shape[1]//2)
    y=yy+dy+(v.shape[0]//2)
    ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
    on=(x>=0)&(y>=0)&(x<v.shape[1]-1)&(y<v.shape[0]-1)
    ix,iy=np.clip(ix,0,v.shape[1]-2),np.clip(iy,0,v.shape[0]-2)
    u,w=x-ix,y-iy
    z=np.zeros(v.shape)
    for weight,i,j in (((1-u)*(1-w),ix,iy),(u*(1-w),ix+1,iy),((1-u)*w,ix,iy+1),(u*w,ix+1,iy+1)):
        on&=(weight==0)|valid[j,i]
        z+=weight*np.where(weight==0,0,v[j,i])
    return z,on


def optimize(long,short,clean,xx,yy,train,grid,min_samples):
    frames=[]
    stable=train.copy()
    for dx in grid:
        for dy in grid:
            v,valid=interpolator(short,clean,xx,yy,dx,dy)
            stable&=valid
            frames.append((float(dx),float(dy),v,valid))
    if stable.sum()<min_samples:
        raise ValueError("Fixed registration support too small")
    scores=[float(np.sqrt(np.mean((v[stable]-long[stable])**2))) for _,_,v,_ in frames]
    i=int(np.argmin(scores))
    zero=next(k for k,(dx,dy,_,_) in enumerate(frames) if dx==dy==0)
    return frames[i],dict(trainingPixels=int(stable.sum()),rmsBefore=scores[zero],rmsAfter=scores[i])


def run():
    raw=(root/"protocollo.json").read_bytes()
    spec=json.loads(raw)
    ref=checked(parent/"riscontro.json",spec["parentReportSha"]).read_bytes()
    protocol=(parent/"protocollo.json").read_bytes()
    if hashlib.sha256(protocol).hexdigest()!=json.loads(ref)["protocolSha256"]:
        raise ValueError("Parent protocol differs")
    cfg=json.loads(protocol)
    src=checked(parent/"verifica.py",spec["engineSha"]).read_bytes()
    functions=[n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef) and n.name in {"frame","component","edge_stats"}]
    env=dict(np=np,fits=fits,observation=observation,checked=checked)
    exec(compile(ast.Module(body=functions,type_ignores=[]),"pinned_source.py","exec"),env)
    previous=json.loads(checked(shared/"riscontro.json",cfg["pins"]["common"]).read_bytes())
    a,b=(json.loads(checked(observation/f"protocollo-{id}.json",cfg["pins"][role]).read_bytes())
         for role,id in (("primary","jfdp02vfq"),("replicate","jfdp02vdq")))
    meta=[a["inputs"][0],b["inputs"][0],*a["inputs"][1:]]
    if [r["exptime"] for r in meta]!=[150,150,40,40] or (astropy.__version__,np.__version__)!=("7.2.0","2.3.5"):
        raise ValueError("Exposure or runtime differs")
    pam=fits.getdata(checked(observation/"wfc1_newpam.fits",a["pam"]["1"]))
    cap=cfg["sky"][1]
    yy,xx=np.mgrid[-cap:cap+1,-cap:cap+1]
    r=np.hypot(xx,yy)
    aperture=r<=cfg["radius"]
    samples=[env["frame"](row,xy,pam,cap) for row,xy in zip(meta,previous["centersXY"],strict=True)]
    clean=[np.isin(q,[0,64])&np.isfinite(v) for v,q in samples]
    sky=np.logical_and.reduce(clean)&(r>=cfg["sky"][0])&(r<=cap)
    if sky.sum()<400:
        raise ValueError("Insufficient background support")
    rates=[v-np.median(v[sky]) for v,q in samples]
    grid=np.arange(spec["gridLow"],spec["gridHigh"]+spec["gridStep"]/2,spec["gridStep"])
    results=[]
    for deep in (0,1):
        mask=env["component"](samples[deep][1],cap,cfg["expectedComponentPixels"])
        my,mx=np.where(mask)
        distance=np.min(np.hypot(yy[:,:,None]-(my-cap),xx[:,:,None]-(mx-cap)),axis=2)
        mn,mx=spec["trainingAnnulus"]
        train=(r>=mn)&(r<=mx)&clean[deep]&(distance>=spec["guardAroundTrail"])
        aligned=[]
        alignment=[]
        for i in (2,3):
            (dx,dy,v,valid),fit=optimize(rates[deep],rates[i],clean[i],xx,yy,train,grid,spec["minimumTrainingPixels"])
            aligned.append((v,valid))
            alignment.append(dict(short=meta[i]["file"],dx=dx,dy=dy,**fit))
        support=(clean[deep]|mask)&clean[2]&clean[3]&aligned[0][1]&aligned[1][1]&aperture
        n=int(support.sum())
        if not support[mask].all() or not n:
            raise ValueError("Missing trail support")
        coverage=n/int(aperture.sum())
        cases=[]
        for mode,shorts in (("INTEGER",rates[2:]),("WING_SUBPIXEL",[v for v,_ in aligned])):
            for i in (0,1):
                values=[]
                guide,target=shorts[i],shorts[1-i]
                truth=float(target[support].sum())
                if truth<=0:
                    raise ValueError("Held-out flux not positive")
                for width in [None,*cfg["widths"]]:
                    if width is None:
                        v=rates[deep]
                    else:
                        w=mask.astype(float) if width==0 else .5*(1+np.cos(np.pi*np.minimum(distance/width,1)))
                        v=rates[deep]+(guide-rates[deep])*w
                    e=v-target
                    bias=100*float(e[support].sum())/truth
                    values.append(dict(method="RECORDED_LONG" if width is None else f"WIDTH_{width}",
                                       fluxErrorPct=bias,withinFivePercent=abs(bias)<=spec["maximumAbsoluteFluxErrorPct"],
                                       **env["edge_stats"](e,mask,support)))
                if mode == "WING_SUBPIXEL":
                    for lo,hi in spec["wingAnnuli"]:
                        wings=support & clean[deep] & ~mask & (distance>=spec["guardAroundTrail"]) & (r>=lo) & (r<=hi)
                        count=int(wings.sum())
                        orig_wings,guide_wings,target_wings=(float(img[wings].sum()) for img in (rates[deep],guide,target))
                        usable=count>=spec["wingMinimumPixels"] and min(orig_wings,guide_wings,target_wings)>0
                        if usable:
                            scale=orig_wings/guide_wings
                            predicted=float(guide[support].sum())*scale
                            bias=100*(predicted-truth)/truth
                            short_check=100*(float(guide[support].sum())*target_wings/guide_wings-truth)/truth
                        else:
                            scale=bias=short_check=None
                        values.append(dict(method="WING_APERTURE_TRANSFER", annulus=[lo,hi], cleanWingPixels=count,
                            scale=scale, fluxErrorPct=bias, guideVsHeldoutWingOnlyErrorPct=short_check,
                            withinFivePercent=usable and abs(bias)<=spec["maximumAbsoluteFluxErrorPct"]))
                cases.append(dict(mode=mode,guide=meta[2+i]["file"],heldout=meta[3-i]["file"],values=values))
        results.append(dict(long=meta[deep]["file"],coverage=coverage,supportPixels=n,
                            coverageAccepted=coverage>=spec["minimumApertureCoverage"],alignment=alignment,cases=cases))
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema=spec["schema"],protocolSha256=hashlib.sha256(raw).hexdigest(),results=results,
                       scientificClosures=0,nativeExecutions=0),f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    run()
