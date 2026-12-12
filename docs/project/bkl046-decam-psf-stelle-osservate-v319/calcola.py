from collections import Counter
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
PRIOR=Path("O:/BKL046-DECam-M83-centratura-v298")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

plan=json.loads(pinned(ROOT/"protocollo.json","4a8f86f42c0eb915fb2779d7c44369557563cbaacf74ea107fb6a62673d1863b"))
centers=json.loads(pinned(PRIOR/"riscontro.json",plan["centersSha256"]))
helper=PRIOR/"calcola.py"
defs,marker,_=pinned(helper,plan["helperSha256"]).decode().partition("\ndef fluxes")
require(marker,"Pinned setup boundary missing")
scope={"__file__":str(helper),"__name__":"pinned_helpers"}
exec(compile(defs,str(helper),"exec"),scope)
np,images,aperture=[scope[k] for k in ("np","images","aperture")]
half=aperture["half"]
x,y=aperture["xx"],aperture["yy"]
phase=(-.75,-.375,0.,.375,.75)
widths=tuple(np.arange(1.,7.1,.5))
grid={key:list(product(phase,phase,widths,beta)) for key,beta in (("gaussian",[None]),("moffat",[1.5,2.5,4.]))}

def template(dx,dy,params,order):
    px,py,w,beta=params
    node,weight=np.polynomial.legendre.leggauss(order)
    z=(dx[:,None,None]-px+node[None,:,None]/2)**2+(dy[:,None,None]-py+node[None,None,:]/2)**2
    if beta is None:
        a=4*math.log(2)/w**2
        f=np.exp(-a*z)
    else:
        a=w/(2*math.sqrt(2**(1/beta)-1))
        f=(1+z/a**2)**(-beta)
    return np.einsum("ijk,j,k->i",f,weight,weight)/4

def score(actual,predicted,idx):
    denominator=float(np.sum(actual[idx]**2))
    if not denominator>0:
        return None
    return float(np.sum((actual[idx]-predicted[idx])**2))/denominator

def model(actual,dx,dy,parity,outer,key):
    parameters=grid[key]
    templates=np.stack([template(dx,dy,p,4) for p in parameters])
    chosen=[]
    prediction=np.zeros_like(actual)
    recheck=np.zeros_like(actual)
    for k in (0,1):
        train=parity==k
        library=templates[:,train]
        z=actual[train]
        numer=np.sum(library*z[None,:],axis=1)
        denom=np.sum(library**2,axis=1)
        amps=np.maximum(numer/denom,0.)
        costs=np.sum((z[None,:]-library*amps[:,None])**2,axis=1)
        winner=int(np.argmin(costs))
        if not amps[winner]>0:
            return {"status":"NONPOSITIVE_AMPLITUDE"}
        best=parameters[winner]
        prediction[~train]=amps[winner]*templates[winner,~train]
        new=template(dx,dy,best,8)
        updated=max(float(np.sum(new[train]*z)/np.sum(new[train]**2)),0.)
        recheck[~train]=updated*new[~train]
        bx,by,w,beta=best
        chosen.append({"trainingFold":k,"xOffset":bx,"yOffset":by,"fwhm":w,"beta":beta,
                       "gridBoundary":abs(bx)==.75 or abs(by)==.75 or w in (1,7),
                       "betaBoundary":beta in (1.5,4.0)})
    whole=np.ones(actual.shape,dtype=bool)
    return {"status":"OK","folds":chosen,"relativeSseFull":score(actual,prediction,whole),
            "relativeSseOuter":score(actual,prediction,outer),"relativeSseFullOrder8":score(actual,recheck,whole),
            "relativePredictionQuadratureGap":score(prediction,recheck,whole)}

def stamp(frame,quality,center,saturation):
    x0,y0=np.rint(center).astype(int)
    ny,nx=frame.shape
    if not (half<=x0<nx-half and half<=y0<ny-half):
        return {"status":"EDGE"}
    dx,dy=x+x0-center[0],y+y0-center[1]
    d=dx*dx+dy*dy
    circle=d<36
    ring=(d>=49)&(d<100)
    idx=np.s_[y0-half:y0+half+1,x0-half:x0+half+1]
    data=frame[idx].astype(float)
    qual=quality[idx]
    used=circle|ring
    if not (np.isfinite(data[used]).all() and (qual[used]==0).all() and (data[used]<saturation).all()):
        return {"status":"DQ_NONFINITE_OR_SATURATION"}
    bg=aperture["background"](data[ring])
    if bg is None:
        return {"status":"BACKGROUND"}
    actual=(data-bg)[circle]
    parity=(x[circle]+y[circle])%2
    outer=d[circle]>=9
    results={name:model(actual,dx[circle],dy[circle],parity,outer,name) for name in grid}
    return {"status":"OK" if all(r["status"]=="OK" for r in results.values()) else "FIT_UNAVAILABLE",
            "background":bg,"models":results}

fields={}
for field,obj in centers["fields"].items():
    rows=[]
    for visit,stars in obj["measurements"].items():
        with images["opened"](visit,"sci") as sci,images["opened"](visit,"dq") as dq:
            require(sci[0].header["EXPNUM"]==dq[0].header["EXPNUM"],"SCI/DQ mismatch")
            chip=sci["S12"]
            frame,quality=chip.data,dq["S12"].data
            sat=min(chip.header[k] for k in ("SATURATA","SATURATB"))
            for sid,star in stars.items():
                rows.append({"visit":visit,"sourceId":sid,**stamp(frame,quality,star["gaiaCenter"],sat)})
    good=[r["models"] for r in rows if r["status"]=="OK"]
    summary={}
    for metric in ("relativeSseFull","relativeSseOuter"):
        paired=[(r["gaussian"][metric],r["moffat"][metric]) for r in good if all(v[metric] is not None for v in r.values())]
        summary[metric]={"count":len(paired),"moffatWins":sum(b<a for a,b in paired),
                        "medianGaussian":statistics.median(a for a,b in paired) if paired else None,
                        "medianMoffat":statistics.median(b for a,b in paired) if paired else None}
    fields[field]={"status":dict(Counter(r["status"] for r in rows)),"summary":summary,"rows":rows}
report={"schema":plan["schema"], "fields":fields,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
