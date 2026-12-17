from collections import Counter
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).parent
PRIOR=Path("O:/BKL046-DECam-M83-iniezioni-v300/calcola.py")

def require(test,reason):
    if not test:
        raise ValueError(reason)

def pinned(path,pin):
    data=path.read_bytes()
    require(sha256(data).hexdigest()==pin,f"Pin differs: {path}")
    return data

plan=json.loads(pinned(ROOT/"protocollo.json","25624553864726eb6d10bf1c0e8863765a645aed9e54878432d3d66e6074eb50"))
code,marker,_=pinned(PRIOR,plan["runnerSha256"]).decode().partition("\nfields={}")
require(marker,"Pinned setup boundary missing")
scope={"__file__":str(PRIOR),"__name__":"pinned_helpers"}
exec(compile(code,str(PRIOR),"exec"),scope)
np,aperture,images,centers,fit,offsets=[scope[k] for k in ("np","aperture","images","centers","fit","offsets")]
FLUX=10000.
BETA=2.5
x,y=aperture["xx"],aperture["yy"]
half=aperture["half"]

def integral(name,width,phase,order):
    z,w=np.polynomial.legendre.leggauss(order)
    dx,dy=x-phase,y-phase
    d=(dx[:,:,None,None]+z[None,None,:,None]/2)**2+(dy[:,:,None,None]+z[None,None,None,:]/2)**2
    if name=="gaussian":
        alpha=4*math.log(2)/width**2
        density=alpha/math.pi*np.exp(-alpha*d)
        expected=-math.expm1(-alpha*25)
    else:
        alpha=width/(2*math.sqrt(2**(1/BETA)-1))
        density=(BETA-1)/(math.pi*alpha**2)*(1+d/alpha**2)**(-BETA)
        expected=1-(1+25/alpha**2)**(1-BETA)
    return np.sum(density*w[None,None,:,None]*w[None,None,None,:],axis=(2,3))*0.25,expected

def measure(stamp,c):
    ring,rad=c["ring"],c["radiusMask"]
    dx,dy=c["dx"],c["dy"]
    background,=fit(dx[ring],dy[ring],stamp[ring],0)
    return float(np.sum((stamp[rad]-background)*c["weight"][rad]))

cases={}
for name,width,phase in product(("gaussian","moffat"),(1.2,3.0),(0.,.49)):
    dx,dy=x-phase,y-phase
    shift=aperture["off"]
    distance=(dx[:,:,None,None]+shift[None,None,:,None])**2+(dy[:,:,None,None]+shift[None,None,None,:])**2
    weight=np.mean(distance<25,axis=(2,3))
    radius=dx*dx+dy*dy
    a,expect=integral(name,width,phase,8)
    b,_=integral(name,width,phase,16)
    discrepancy=float(np.max(abs(a-b)))
    require(discrepancy<1e-8,"Quadrature discrepancy")
    c={"input":FLUX*b,"weight":weight,"radiusMask":weight>0,"ring":(radius>=49)&(radius<100),
       "truth":FLUX*expect,"quadratureGapOfTotal":discrepancy,"dx":dx,"dy":dy}
    c["apertureOnly"]=float(np.sum(c["input"]*weight))
    try:
        c["noiseless"]=measure(c["input"],c)
        c["noiselessFailure"]=None
    except ValueError as exc:
        c["noiseless"]=None
        c["noiselessFailure"]=str(exc)
    cases[f"{name}/{width:g}/{phase:g}"]=c

fields={}
for field,obj in centers["fields"].items():
    trials={key:[] for key in cases}
    for visit,stars in obj["measurements"].items():
        with images["opened"](visit,"sci") as sci,images["opened"](visit,"dq") as dq:
            require(sci[0].header["EXPNUM"]==dq[0].header["EXPNUM"],"SCI/DQ mismatch")
            chip=sci["S12"]
            frame,quality=chip.data,dq["S12"].data
            sat=min(chip.header[k] for k in ("SATURATA","SATURATB"))
            ny,nx=frame.shape
            for sid,star in stars.items():
                sx,sy=np.rint(star["gaiaCenter"]).astype(int)
                for ox,oy in offsets:
                    x0,y0=sx+ox,sy+oy
                    for name,c in cases.items():
                        row={"visit":visit,"sourceId":sid,"offset":[ox,oy]}
                        if not (half<=x0<nx-half and half<=y0<ny-half):
                            row["status"]="EDGE"
                        else:
                            cut=np.s_[y0-half:y0+half+1,x0-half:x0+half+1]
                            patch=frame[cut].astype(float)
                            flags=quality[cut]
                            used=c["ring"]|c["radiusMask"]
                            if not (np.isfinite(patch[used]).all() and (flags[used]==0).all()):
                                row["status"]="DQ_OR_NONFINITE"
                            else:
                                combined=patch+c["input"]
                                if np.any(combined[c["radiusMask"]]>=sat):
                                    row["status"]="SATURATION"
                                else:
                                    try:
                                        z=measure(combined,c)
                                    except ValueError as exc:
                                        row.update(status="BACKGROUND_FIT",failure=str(exc))
                                    else:
                                        row.update(status="OK",relativeErrorToContinuous=z/c["truth"]-1.,
                                                   relativeErrorToNoiseless=z/c["noiseless"]-1. if c["noiseless"] is not None else None)
                        trials[name].append(row)
    summary={}
    for name,rows in trials.items():
        require(len(rows)==48,"Unexpected trial cardinality")
        stats={}
        for value in ("relativeErrorToContinuous","relativeErrorToNoiseless"):
            values=[r[value] for r in rows if r["status"]=="OK" and r[value] is not None]
            absolute=sorted(map(abs,values))
            stats[value]={"signedMedian":statistics.median(values) if values else None,
                          "p90Absolute":absolute[math.ceil(0.9*len(absolute))-1] if values else None}
        summary[name]={"status":dict(Counter(r["status"] for r in rows)),**stats}
    fields[field]={"summary":summary,"trials":trials}
numerical={k:{"continuousApertureFlux":v["truth"],"noiselessRecovered":v["noiseless"],
              "apertureOnlyFractionalBias":v["apertureOnly"]/v["truth"]-1, "noiselessFailure":v["noiselessFailure"],
              "noiselessFractionalBias":v["noiseless"]/v["truth"]-1 if v["noiseless"] is not None else None,
              "quadratureGapOfTotal":v["quadratureGapOfTotal"]} for k,v in cases.items()}
report={"schema":plan["schema"], "numerical":numerical,"fields":fields,"scientificClosures":0}
with (ROOT / sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
