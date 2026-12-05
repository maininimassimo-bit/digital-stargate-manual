"""Fit exposure-specific stellar profiles on blocks excluded from verification."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

APERTURE="a860ce1f38a878593f60f6dd83c290c0093bf003f22dcf57641c1cada8e9d2aa"
REPORT="fef21e692a16fda7c5e3e19725980e4c24b60bf277d96c37b1ef0f99f8499565"
ENGINE="bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50"
PAM="a5738b6cad94ac6fa69aa38c8f610808454464762be9a84d9bac795a3f974b14"
MODELS=("gauss","moffat")


def pinned(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def namespace(path,pin):
    env=dict(__name__="loaded",np=np,fits=fits,WCS=WCS,Time=Time,cKDTree=cKDTree)
    exec(compile(pinned(path,pin),path.name,"exec"),env)
    return env


def aperture(original,fraction):
    def measure(science,err,dq,xy,exptime,radius):
        result=original(science,err,dq,xy,exptime,radius)
        if result is None or result["fractional"] is None:
            return result
        cx,cy=result["xy"]
        x0,y0=int(round(xy[0]))-11,int(round(xy[1]))-11
        sl=np.s_[y0:y0+23,x0:x0+23]
        image,sigma,dq=science[sl],err[sl],dq[sl]
        j,i=np.mgrid[:23,:23]
        x,y=i+x0-cx,j+y0-cy
        area=fraction(x,y,radius,32)
        core=area>0
        rr=np.hypot(x,y)
        ring=(rr>=7)&(rr<=10)&np.isfinite(image)&np.isfinite(sigma)&(sigma>0)&(dq==0)
        ring_basis=np.column_stack([np.ones(ring.sum()),x[ring],y[ring]])
        core_basis=np.column_stack([np.ones(core.sum()),x[core],y[core]])
        ring_var=sigma[ring].astype(float)**2
        ring_w=ring_basis.T/ring_var
        background=core_basis@np.linalg.solve(ring_w@ring_basis,ring_w)
        stamp=dict(x=x[core],y=y[core],area=area[core],data=image[core]-background@image[ring],
                   coreVar=sigma[core].astype(float)**2,ringVar=ring_var,background=background,
                   value=result["fractional"]["rate"]*exptime,exptime=exptime)
        return dict(**result,stamp=stamp)
    return measure


def density(x,y,params,model):
    sx,sy,rho=params
    steps=(np.arange(4)+.5)/4-.5
    u=(x[:,None,None]+steps[None,:,None])/sx
    v=(y[:,None,None]+steps[None,None,:])/sy
    distance=(u*u+v*v-2*rho*u*v)/(1-rho*rho)
    area=np.pi*sx*sy*np.sqrt(1-rho*rho)
    if model=="gauss":
        values=np.exp(-distance/2)/(2*area)
    else:
        values=1.5*(1+distance)**(-2.5)/area
    return values.mean(axis=(1,2))


def shape(stamps,model):
    x,y,a=[np.concatenate([s[k] for s in stamps]) for k in ("x","y","area")]
    measured=np.concatenate([s["data"]/s["value"] for s in stamps])
    labels=np.repeat(np.arange(len(stamps)),[len(s["data"]) for s in stamps])
    init=(.9,.9,0) if model=="gauss" else (1.7,1.7,0)
    def residual(params):
        p=density(x,y,params,model)
        normal=np.bincount(labels,p*a)
        return p/normal[labels]-measured
    fit=least_squares(residual,init,bounds=([.3,.3,-.6],[3.5,3.5,.6]),
                      loss="soft_l1",f_scale=.025)
    if not fit.success or np.any(fit.active_mask):
        raise ValueError("Unqualified PSF fit")
    return fit.x


def measure(stamp,params,model):
    q=density(stamp["x"],stamp["y"],params,model)
    core_var=stamp["coreVar"]
    # Fixed profile amplitude, retaining the propagated uncertainty of the annular plane.
    weight=q/core_var
    weight/=np.dot(weight,q)
    value=float(weight@stamp["data"])
    if value<=0:
        return None
    sky=weight@stamp["background"]
    var=float(np.dot(weight**2,core_var)+np.dot(sky**2,stamp["ringVar"]))
    t=stamp["exptime"]
    return dict(rate=value/t,variance=var/t**2)


def split(point):
    x,y=(int(v)//96 for v in point)
    return ((73856093*x)^(19349663*y))%3


def metrics(train,test):
    centre=float(np.median([r[0] for r in train]))
    res=np.array([r[0]-centre for r in test])
    s=np.array([r[1] for r in test])
    return dict(medianAbsLogFlux=float(np.median(np.abs(res))),
                p90AbsLogFlux=float(np.percentile(np.abs(res),90)),
                covered=int(np.count_nonzero(np.abs(res)<=1.96*s)),
                medianHalfWidthLogFlux=float(np.median(1.96*s)))


def pair(a,b,base,prior,baseline):
    old=base["pair"](a,b,prior)
    if (old["matchedTest"]!=baseline["matchedTest"] or
        not np.isclose(old["metrics"]["fractional"]["p90AbsResidual"],
                       baseline["metrics"]["fractional"]["p90AbsResidual"],rtol=0,atol=1e-12)):
        raise ValueError("Changed v704 baseline")
    x,y=a[1],b[1]
    ids=sorted(k for k in x.keys()&y.keys() if all("stamp" in cat[k][3] for cat in (x,y)))
    calibration=[sid for sid in ids if split(y[sid][3]["xy"])==1 and
                 all(cat[sid][3]["rate"]/np.sqrt(cat[sid][3]["variance"])>=20 for cat in (x,y))]
    if len(calibration)<20:
        raise ValueError("Insufficient independent profile training")
    fitted=[{m:shape([cat[sid][3]["stamp"] for sid in calibration],m) for m in MODELS} for cat in (x,y)]
    pool=[[],[],[]]
    for sid in ids:
        records=[]
        for cat,params in zip((x,y),fitted,strict=True):
            obj=cat[sid][3]
            measures={"aperture":obj["fractional"]}
            measures.update({m:measure(obj["stamp"],params[m],m) for m in MODELS})
            records.append(measures)
        if not all(item for record in records for item in record.values()):
            continue
        row={}
        for m in records[0]:
            u,v=(record[m] for record in records)
            row[m]=(float(np.log(u["rate"]/v["rate"])),
                    float(np.sqrt(u["variance"]/u["rate"]**2+v["variance"]/v["rate"]**2)))
        pool[split(y[sid][3]["xy"])].append(row)
    train,_,test=pool
    if min(len(train),len(test))<20:
        raise ValueError("Insufficient matched support")
    return dict(profileTrainingSources=len(calibration),estimation=len(train),verification=len(test),
        fits=[{k:v.tolist() for k,v in branches.items()} for branches in fitted],
        models={m:metrics([r[m] for r in train],[r[m] for r in test]) for m in ("aperture",*MODELS)})


def main(root):
    d=root/"BKL046-F656N-30Dor-apertura-frazionaria-v704"
    old=json.loads(pinned(d/"riscontro.json",REPORT))
    base=namespace(d/"apertura.py",APERTURE)
    vis=root/"BKL046-F656N-verifica-visite-30Dor-v702"
    env=namespace(vis/"verifica.py",base["ANALYSIS"])
    selector=namespace(vis/"seleziona.py",env["SELECTION"])
    prior=json.loads(pinned(vis/"riscontro.json",base["RESULT"]))
    proto=json.loads(pinned(vis/"protocollo.json",env["PROTOCOL"]))
    manifest=json.loads(pinned(vis/"ingressi.json",base["MANIFEST"]))
    ns=namespace(root/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py",ENGINE)
    ns["FITS"]={row["root"]:(row["file"],row["sha256"]) for row in manifest}
    ns["photometry"]=aperture(base["photocall"](ns["photometry"]),base["fractions"])
    ids,tracks=selector["catalogue"](vis/"gaia-mast-response.json")
    pam=fits.getdata(ns["checked"](root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",PAM))
    photos={key:ns["load"](root,key,ids,tracks,pam) for key in sorted(ns["FITS"])}
    results={}
    for p in proto["verificationPairs"]:
        name=p["name"]
        results[name]=pair(photos[p["input"]],photos[p["reference"]],base,
                           prior["results"][name],old["results"][name])
    print(json.dumps(dict(schema="BKL046-30Dor-psf-shape-v707",results=results,
                          scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.optimize import least_squares
    from scipy.spatial import cKDTree
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]))
