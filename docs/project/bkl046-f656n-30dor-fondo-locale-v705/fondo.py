"""Compare local background estimates on the frozen 30 Doradus visit pairs."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

V704="a860ce1f38a878593f60f6dd83c290c0093bf003f22dcf57641c1cada8e9d2aa"
REPORT704="fef21e692a16fda7c5e3e19725980e4c24b60bf277d96c37b1ef0f99f8499565"
ENGINE699="bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50"
PAM="a5738b6cad94ac6fa69aa38c8f610808454464762be9a84d9bac795a3f974b14"
METHODS=("plane","quadratic","huber")


def pinned(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def namespace(path,pin):
    env=dict(__name__="loaded",np=np,fits=fits,WCS=WCS,Time=Time,cKDTree=cKDTree)
    exec(compile(pinned(path,pin),path.name,"exec"),env)
    return env


def design(x,y,quadratic):
    a,b=x/10,y/10
    columns=[np.ones(len(a)),a,b]
    if quadratic:
        columns.extend((a*a,a*b,b*b))
    return np.column_stack(columns)


def weights(model,basis,data,sigma):
    inv=1/sigma**2
    if model!="huber":
        return inv
    use=inv.copy()
    for _ in range(8):
        coef=np.linalg.solve(basis.T@(basis*use[:,None]),basis.T@(use*data))
        delta=(data-basis@coef)/sigma
        scale=max(1.,1.4826*float(np.median(np.abs(delta-np.median(delta)))))
        ratio=np.maximum(1.,np.abs(delta)/(1.345*scale))
        use=inv/ratio
    return use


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
        data=image[ring].astype(float)
        skyerr=sigma[ring].astype(float)
        counted=float(area[core]@image[core].astype(float))
        varcore=float(np.dot(area[core]**2,sigma[core].astype(float)**2))
        outputs={"plane":result["fractional"]}
        for model in METHODS[1:]:
            b=design(x[ring],y[ring],model=="quadratic")
            native=design(x[core],y[core],model=="quadratic")
            w=weights(model,b,data,skyerr)
            coeff=(np.linalg.solve(b.T@(b*w[:,None]),area[core]@native)@b.T)*w
            source=float(counted-coeff@data)
            var=float(varcore+np.dot(coeff**2,skyerr**2))
            outputs[model]=dict(rate=source/exptime,variance=var/exptime**2) if source>0 else None
        return dict(**result,background=outputs)
    return measure


def metrics(rows,model,centre):
    y=np.array([r[model][0]-centre for r in rows])
    err=np.array([r[model][1] for r in rows])
    z=np.abs(y/err)
    return dict(n=len(rows),medianAbsLogFlux=float(np.median(np.abs(y))),
                p90AbsLogFlux=float(np.percentile(np.abs(y),90)),
                p90Standardized=float(np.percentile(z,90)),
                medianNominalHalfWidth=float(np.median(1.96*err)),
                nominalCovered=int(np.count_nonzero(z<=1.96)))


def pair(old,a,b,name,base_eval,v702):
    previous=base_eval(a,b,v702)
    for k in ("matchedEstimation","matchedTest","originalTest"):
        if previous[k]!=old[k]:
            raise ValueError(f"Changed v704 support: {name}")
    for k in ("p90AbsResidual","medianAbsResidual","p90Standardized","nominalCovered"):
        if not np.isclose(previous["metrics"]["fractional"][k],old["metrics"]["fractional"][k],rtol=0,atol=1e-12):
            raise ValueError(f"Changed v704 metric: {name}/{k}")
    x,y=a[1],b[1]
    pool=[[],[],[]]
    for sid in sorted(x.keys()&y.keys()):
        u,v=x[sid][3],y[sid][3]
        if "background" not in u or "background" not in v:
            continue
        if not all(u["background"][m] and v["background"][m] for m in METHODS):
            continue
        bx,by=(int(z)//96 for z in v["xy"])
        block=((73856093*bx)^(19349663*by))%3
        row={}
        for m in METHODS:
            c,d=u["background"][m],v["background"][m]
            delta=float(np.log(c["rate"]/d["rate"]))
            err=float(np.sqrt(c["variance"]/c["rate"]**2+d["variance"]/d["rate"]**2))
            row[m]=(delta,err)
        pool[block].append(row)
    train,_,test=pool
    if min(len(train),len(test))<20:
        raise ValueError(f"Insufficient common support: {name}")
    return dict(originalFractionalTest=old["matchedTest"],commonTest=len(test),commonEstimate=len(train),
                models={k:metrics(test,k,float(np.median([r[k][0] for r in train]))) for k in METHODS})


def main(root):
    d=root/"BKL046-F656N-30Dor-apertura-frazionaria-v704"
    old=json.loads(pinned(d/"riscontro.json",REPORT704))
    fraction=namespace(d/"apertura.py",V704)
    vis=root/"BKL046-F656N-verifica-visite-30Dor-v702"
    env=namespace(vis/"verifica.py",fraction["ANALYSIS"])
    selector=namespace(vis/"seleziona.py",env["SELECTION"])
    protocol=json.loads(pinned(vis/"protocollo.json",env["PROTOCOL"]))
    manifest=json.loads(pinned(vis/"ingressi.json",fraction["MANIFEST"]))
    ns=namespace(root/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py",ENGINE699)
    ns["FITS"]={row["root"]:(row["file"],row["sha256"]) for row in manifest}
    ns["photometry"]=aperture(fraction["photocall"](ns["photometry"]),fraction["fractions"])
    ids,tracks=selector["catalogue"](vis/"gaia-mast-response.json")
    pam=fits.getdata(ns["checked"](root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",PAM))
    images={k:ns["load"](root,k,ids,tracks,pam) for k in sorted(ns["FITS"])}
    results={}
    prior=json.loads(pinned(vis/"riscontro.json",fraction["RESULT"]))
    for p in protocol["verificationPairs"]:
        name=p["name"]
        results[name]=pair(old["results"][name],images[p["input"]],images[p["reference"]],
                           name,fraction["pair"],prior["results"][name])
    print(json.dumps(dict(schema="BKL046-30Dor-background-models-v705",results=results,
                          scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.spatial import cKDTree
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]))
