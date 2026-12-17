from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np

def pinned(path,pin):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path}")
    return raw

plan=json.loads(pinned(ROOT/"protocollo.json","3a4c8cbfcc2b1d61263e55d23f0aebb573ae41e717646b0d829dee8d3550f531"))
previous=Path("O:/BKL046-DECam-M83-fondo-spaziale-v299")
spatial=json.loads(pinned(previous/"riscontro.json",plan["spatialReportSha256"]))
code_path=previous/"calcola.py"
code=pinned(code_path,"dd469e35d10d8a5397fc61e6a9ae720e0f00e555c7ce065069cec3fbc68bc0be").decode()
scope={"__file__":str(code_path),"__name__":"pinned_helpers"}
exec(compile(code.split("\nfields={}",1)[0],str(code_path),"exec"),scope)
images,aperture,centers=scope["images"],scope["aperture"],scope["centers"]
fit,design=scope["fit"],scope["design"]
models=("constant","affine","quadratic")
offsets=((24,0),(-24,0),(0,24),(0,-24))
fwhms=(3,5)

def inject(image,quality,xy,input_flux,fwhm,sat):
    half=aperture["half"]
    x,y=np.rint(xy).astype(int)
    ny,nx=image.shape
    if not (half<=x<nx-half and half<=y<ny-half):
        return {"status":"edge"}
    dx=aperture["xx"]+x-xy[0]
    dy=aperture["yy"]+y-xy[1]
    obs=image[y-half:y+half+1,x-half:x+half+1].astype(float)
    qual=quality[y-half:y+half+1,x-half:x+half+1]
    off=aperture["off"]
    distance=(dx[:,:,None,None]+off[None,None,:,None])**2+(dy[:,:,None,None]+off[None,None,None,:])**2
    weight=np.mean(distance<25,axis=(2,3))
    radius2=dx*dx+dy*dy
    ring=(radius2>=49)&(radius2<100)
    inside=weight>0
    use=inside|ring
    if not (np.isfinite(obs[use]).all() and (qual[use]==0).all()):
        return {"status":"DQ_or_nonfinite"}
    psf=np.exp(-4*math.log(2)*radius2/fwhm**2)
    additive=psf*(input_flux/float(np.sum(psf[inside]*weight[inside])))
    combined=obs+additive
    if np.any(combined[inside]>=sat):
        return {"status":"saturation"}
    measurements={}
    for degree,name in enumerate(models):
        try:
            coef=fit(dx[ring],dy[ring],combined[ring],degree)
        except ValueError as exc:
            return {"status":"background_fit","model":name,"reason":str(exc)}
        pred=design(dx[inside],dy[inside],degree)@coef
        measured=float(np.sum((combined[inside]-pred)*weight[inside]))
        measurements[name]=measured/input_flux
    return {"status":"OK","ratios":measurements}

def describe(values):
    absolute=sorted(abs(x-1) for x in values)
    return {"count":len(values),"medianAbsFraction":statistics.median(absolute) if absolute else None,
            "p90AbsFraction":absolute[math.ceil(0.9*len(absolute))-1] if absolute else None,
            "nonpositive":sum(x<=0 for x in values)}

def contrast_drift(records,name):
    values=[]
    for a,b in combinations(sorted(records),2):
        pairs=sorted(records[a].keys() & records[b].keys())
        for s,t in combinations(pairs,2):
            ratios=[records[v][sid].get("ratios",{}).get(name) for v,sid in ((a,s),(a,t),(b,s),(b,t))]
            if any(r is None or r<=0 for r in ratios):
                continue
            u,v,w,x=ratios
            values.append(abs(-2.5*math.log10(w/x)+2.5*math.log10(u/v)))
    return values

fields={}
for field,obj in centers["fields"].items():
    coords=obj["measurements"]
    stars=sorted(next(iter(coords.values())))
    target_flux={sid:statistics.median(r[sid]["fluxes"]["gaia_primary"] for r in coords.values()) for sid in stars}
    entries={f"{fwhm}":{f"{dx},{dy}":{} for dx,dy in offsets} for fwhm in fwhms}
    for visit,objects in coords.items():
        with images["opened"](visit,"sci") as sci,images["opened"](visit,"dq") as dq:
            if sci[0].header["EXPNUM"]!=dq[0].header["EXPNUM"]:
                raise ValueError("SCI/DQ mismatch")
            chip=sci["S12"]
            image,quality=chip.data,dq["S12"].data
            sat=min(chip.header[k] for k in ("SATURATA","SATURATB"))
            for fwhm in fwhms:
                for dx,dy in offsets:
                    entries[str(fwhm)][f"{dx},{dy}"][visit]={
                        sid:inject(image,quality,np.array(objects[sid]["gaiaCenter"])+[dx,dy],target_flux[sid],fwhm,sat) for sid in stars
                    }
    summary={}
    for fwhm, groups in entries.items():
        stamps=[z for offsets_by_visit in groups.values() for v in offsets_by_visit.values() for z in v.values()]
        status=Counter(z["status"] for z in stamps)
        per_model={}
        for name in models:
            recovery=describe([z["ratios"][name] for z in stamps if z["status"]=="OK"])
            dd=[x for r in groups.values() for x in contrast_drift(r,name)]
            per_model[name]={"recovery":recovery,"visitDoubleDiffCount":len(dd),
                             "maxVisitDoubleDiffMag":max(dd) if dd else None,
                             "medianVisitDoubleDiffMag":statistics.median(dd) if dd else None}
        summary[fwhm]={"status":dict(status),"models":per_model}
    fields[field]={"inputApertureFlux":target_flux,"measuredStarsV299":spatial["fields"][field]["outcome"],
                   "summary":summary,"injections":entries}
report={"schema":plan["schema"], "fields":fields,"scientificClosures":0}
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
