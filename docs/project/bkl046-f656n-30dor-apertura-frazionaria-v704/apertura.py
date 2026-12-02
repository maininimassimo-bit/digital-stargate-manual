"""Compare integer aperture membership with fractional coverage on matched UVIS2 pixels."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

ANALYSIS="098c6d15051c729e3c6a044cfa7902a2db264145309eab3765d5152b3ac05ac8"
MANIFEST="c5419d69f1aabe4417484538b33470a2d75dcb410f6b9a10addcf77512ad2b8c"
RESULT="5723b7de701886aaba316430133bc480ce94c5288aef1a7f7cf3cfde1b66cb07"


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def fractions(x,y,radius,steps):
    d=np.hypot(x,y)
    area=(d+np.sqrt(.5)<=radius).astype(float)
    boundary=(area==0)&(d-np.sqrt(.5)<radius)
    offset=(np.arange(steps)+.5)/steps-.5
    x_sub=x[boundary,None,None]+offset[None,:,None]
    y_sub=y[boundary,None,None]+offset[None,None,:]
    area[boundary]=(x_sub*x_sub+y_sub*y_sub<=radius**2).mean(axis=(1,2))
    return area


def photocall(original):
    def measure(science,err,dq,xy,exptime,radius):
        if radius!=3:
            return None
        base=original(science,err,dq,xy,exptime,radius)
        if base is None:
            return None
        cx,cy=base["xy"]
        x0,y0=int(round(xy[0]))-11,int(round(xy[1]))-11
        sl=np.s_[y0:y0+23,x0:x0+23]
        data,sigma,flag=science[sl],err[sl],dq[sl]
        j,i=np.mgrid[:23,:23]
        x,y=i+x0-cx,j+y0-cy
        area=fractions(x,y,radius,32)
        relerr=float(abs(area.sum()/(np.pi*radius**2)-1))
        if relerr>.002:
            raise ValueError("Geometry quadrature error")
        good=np.isfinite(data)&np.isfinite(sigma)&(sigma>0)&(flag==0)
        core=area>0
        if not good[core].all():
            return dict(**base,fractional=None)
        ring=good&(np.hypot(x,y)>=7)&(np.hypot(x,y)<=10)
        xs=np.column_stack([np.ones(ring.sum()),x[ring],y[ring]])
        xc=np.column_stack([np.ones(core.sum()),x[core],y[core]])
        sv=sigma[ring].astype(float)**2
        target=area[core]@xc
        coeff=np.linalg.solve(xs.T@(xs/sv[:,None]),target)@xs.T/sv
        flux=float(area[core]@data[core].astype(float)-coeff@data[ring])
        var=float(np.dot(area[core]**2,sigma[core].astype(float)**2)+np.dot(coeff**2,sv))
        if flux<=0:
            return dict(**base,fractional=None)
        return dict(**base,fractional=dict(rate=flux/exptime,variance=var/exptime**2,areaError=relerr))
    return measure


def pair(calculation,reference,prior):
    aset,bset=calculation[1],reference[1]
    pool=[[],[],[]]
    old_test={r["source"]:r["residual"] for r in prior["verificationRows"]}
    verified_tests=0
    for sid in sorted(aset.keys()&bset.keys()):
        u,v=aset[sid][3],bset[sid][3]
        x,y=v["xy"]
        block=(int(x)//96,int(y)//96)
        z=((73856093*block[0])^(19349663*block[1]))%3
        nominal=float(np.log(u["rate"]/v["rate"]))
        if z==2:
            if not np.isclose(nominal,old_test[sid],rtol=0,atol=1e-12):
                raise ValueError("v702 baseline differs")
            verified_tests+=1
        a,b=u["fractional"],v["fractional"]
        if a is None or b is None:
            continue
        def sigma(a,b):
            return float(np.sqrt(a["variance"]/a["rate"]**2+b["variance"]/b["rate"]**2))
        r=float(np.log(a["rate"]/b["rate"]))
        pool[z].append((sid,nominal,r,sigma(u,v),sigma(a,b)))
    if verified_tests!=len(old_test):
        raise ValueError("Incomplete v702 replay")
    estimation,_,test=pool
    if min(len(estimation),len(test))<20:
        return dict(status="INSUFFICIENT_SAMPLE",matchedEstimation=len(estimation),
                    matchedTest=len(test),originalTest=verified_tests)
    metrics={}
    for mode,c,s in (("integer",1,3),("fractional",2,4)):
        zero=float(np.median([row[c] for row in estimation]))
        res=np.array([row[c]-zero for row in test])
        err=np.array([row[s] for row in test])
        z=np.abs(res)/err
        metrics[mode]=dict(logZeroPoint=zero,medianAbsResidual=float(np.median(np.abs(res))),
                          p90AbsResidual=float(np.percentile(np.abs(res),90)),
                          nominalCovered=int(np.count_nonzero(z<=1.96)),
                          p90Standardized=float(np.percentile(z,90)),
                          overAbsPointTwo=int(np.count_nonzero(np.abs(res)>.2)))
    return dict(status="MEASURED",matchedEstimation=len(estimation),matchedTest=len(test),
                originalTest=verified_tests,metrics=metrics)


def main(root):
    work=root/"BKL046-F656N-verifica-visite-30Dor-v702"
    env=dict(__name__="v702",np=np,fits=fits,WCS=WCS,Time=Time,cKDTree=cKDTree)
    exec(compile(checked(work/"verifica.py",ANALYSIS),"v702/verifica.py","exec"),env)
    prior=json.loads(checked(work/"riscontro.json",RESULT))
    protocol=json.loads(checked(work/"protocollo.json",env["PROTOCOL"]))
    manifest=json.loads(checked(work/"ingressi.json",MANIFEST))
    select=env["namespace"](work/"seleziona.py",env["SELECTION"])
    v699=root/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py"
    ns=env["namespace"](v699,"bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50")
    ns["FITS"]={row["root"]:(row["file"],row["sha256"]) for row in manifest}
    ns["photometry"]=photocall(ns["photometry"])
    ids,tracks=select["catalogue"](work/"gaia-mast-response.json")
    pam=fits.getdata(ns["checked"](root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",
                                  "a5738b6cad94ac6fa69aa38c8f610808454464762be9a84d9bac795a3f974b14"))
    images={k:ns["load"](root,k,ids,tracks,pam) for k in sorted(ns["FITS"])}
    results={}
    for p in protocol["verificationPairs"]:
        name=p["name"]
        results[name]=pair(images[p["input"]],images[p["reference"]],prior["results"][name])
    area_errors=[m[3]["fractional"]["areaError"] for _,catalogue in images.values()
                 for m in catalogue.values() if m[3]["fractional"] is not None]
    print(json.dumps(dict(schema="BKL046-30Dor-fractional-aperture-v704",maxAreaRelativeError=max(area_errors),
                          subgrid=32,results=results,scientificClosures=0),indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.spatial import cKDTree
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]))
