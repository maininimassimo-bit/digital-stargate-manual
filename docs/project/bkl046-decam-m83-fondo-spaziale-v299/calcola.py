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

def design(x,y,degree):
    basis=[np.ones_like(x),x/10,y/10,x*x/100,x*y/100,y*y/100]
    return np.stack(basis[:(1,3,6)[degree]],axis=-1)

def fit(x,y,z,degree):
    a=design(x,y,degree)
    keep=np.ones(len(z),dtype=bool)
    for step in range(4):
        if keep.sum()<40:
            raise ValueError("background support below minimum")
        if degree==0:
            coef=np.array([np.median(z[keep])])
        else:
            coef,_,rank,_=np.linalg.lstsq(a[keep],z[keep],rcond=None)
            if rank!=a.shape[1]:
                raise ValueError("background design rank deficient")
        if step==3:
            return coef
        r=z[keep]-a[keep]@coef
        median=np.median(r)
        sigma=1.4826*np.median(abs(r-median))
        if not sigma>0:
            raise ValueError("background scatter not positive")
        retained=abs(r-median)<=3.5*sigma
        if retained.all():
            return coef
        keep[keep]=retained

def models(image,quality,xy,baseline,aperture):
    half=aperture["half"]
    x,y=np.rint(xy).astype(int)
    ix,iy=aperture["xx"],aperture["yy"]
    dx=ix+x-xy[0]
    dy=iy+y-xy[1]
    obs=image[y-half:y+half+1,x-half:x+half+1].astype(float)
    qual=quality[y-half:y+half+1,x-half:x+half+1]
    off=aperture["off"]
    distance=(dx[:,:,None,None]+off[None,None,:,None])**2+(dy[:,:,None,None]+off[None,None,None,:])**2
    weight=np.mean(distance<25,axis=(2,3))
    ring=(dx*dx+dy*dy>=49)&(dx*dx+dy*dy<100)
    use=ring|(weight>0)
    if not (np.isfinite(obs[use]).all() and (qual[use]==0).all()):
        raise ValueError("DQ SCI differ from original")
    hx,hy,z=dx[ring],dy[ring],obs[ring]
    parity=(ix[ring]+iy[ring])%2
    results={}
    for degree,name in enumerate(("constant","affine","quadratic")):
        errors=[]
        for k in (0,1):
            train=parity==k
            coef=fit(hx[train],hy[train],z[train],degree)
            errors.extend(abs(z[~train]-design(hx[~train],hy[~train],degree)@coef))
        coef=fit(hx,hy,z,degree)
        inside=weight>0
        pred=design(dx[inside],dy[inside],degree)@coef
        flux=float(np.sum((obs[inside]-pred)*weight[inside]))
        if degree==0 and flux!=baseline:
            raise ValueError(f"Constant flux differs {flux} {baseline}")
        results[name]={"heldOutMedianAbsoluteDetectorUnits":float(np.median(errors)),
                       "fluxDetectorUnits":flux if flux>0 else None}
    return results

plan=json.loads(pinned(ROOT/"protocollo.json","0d5fac1ab4a638174907f83921a74f606f39f82749a38b239d002d7dd460459d"))
previous=Path("O:/BKL046-DECam-M83-centratura-v298")
centers=json.loads(pinned(previous/"riscontro.json",plan["centerReportSha256"]))
code_path=previous/"calcola.py"
code=pinned(code_path,"f57f720ca5720ad4c1febec72a1ba4743719a2fe2ee545633f9b3ab0e0aa0e63").decode()
scope={"__file__":str(code_path),"__name__":"pinned_helpers"}
exec(compile(code.split("\ndef fluxes",1)[0],str(code_path),"exec"),scope)
images,aperture=scope["images"],scope["aperture"]
fields={}
for field,ref in centers["fields"].items():
    values={}
    for v,stars in ref["measurements"].items():
        with images["opened"](v,"sci") as sci,images["opened"](v,"dq") as dq:
            if sci[0].header["EXPNUM"]!=dq[0].header["EXPNUM"]:
                raise ValueError("SCI/DQ mismatch")
            values[v]={sid:models(sci["S12"].data,dq["S12"].data,np.array(star["gaiaCenter"]),star["fluxes"]["gaia_primary"],aperture)
                       for sid,star in stars.items()}
    names=("constant","affine","quadratic")
    visits=scope["frozen"]["fields"][field]["visits"]
    stars=sorted(values[visits[0]])
    outcome={}
    for name in names:
        stamps=[d[name] for by_star in values.values() for d in by_star.values()]
        quality_median=statistics.median(s["heldOutMedianAbsoluteDetectorUnits"] for s in stamps)
        flux={v:{s:d[name]["fluxDetectorUnits"] for s,d in r.items()} for v,r in values.items()}
        missing=sum(z is None for d in flux.values() for z in d.values())
        row={"medianOfHeldOutStampMedians":quality_median,"missingFluxes":missing}
        if missing==0:
            dd=[abs(-2.5*math.log10(flux[v2][a]/flux[v2][b])+2.5*math.log10(flux[v1][a]/flux[v1][b]))
                for v1,v2 in combinations(visits,2) for a,b in combinations(stars,2)]
            row.update(maxDoubleDifferenceMag=max(dd),medianDoubleDifferenceMag=statistics.median(dd))
        outcome[name]=row
    fields[field]={"stamps":values,"outcome":outcome,"baselineVerified":True}
report={"schema":plan["schema"], "fields":fields,"scientificClosures":0}
with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
