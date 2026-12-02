"""Measure F656N flux using centres transferred by an independently fitted WCS."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

APERTURE="a860ce1f38a878593f60f6dd83c290c0093bf003f22dcf57641c1cada8e9d2aa"
REPORT="fef21e692a16fda7c5e3e19725980e4c24b60bf277d96c37b1ef0f99f8499565"
ENGINE="bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50"
PAM="a5738b6cad94ac6fa69aa38c8f610808454464762be9a84d9bac795a3f974b14"
METHODS=("local","translated","affine")


def pinned(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def namespace(path,pin):
    env=dict(__name__="loaded",np=np,fits=fits,WCS=WCS,Time=Time,cKDTree=cKDTree)
    exec(compile(pinned(path,pin),path.name,"exec"),env)
    return env


def centre_measure(science,err,dq,xy,exptime,fractions):
    x,y=xy
    if not (12<x<science.shape[1]-13 and 12<y<science.shape[0]-13):
        return None
    x0,y0=int(round(x))-11,int(round(y))-11
    sl=np.s_[y0:y0+23,x0:x0+23]
    data,sigma,flag=science[sl],err[sl],dq[sl]
    j,i=np.mgrid[:23,:23]
    xx,yy=i+x0-x,j+y0-y
    good=np.isfinite(data)&np.isfinite(sigma)&(sigma>0)&(flag==0)
    area=fractions(xx,yy,3,32)
    core=area>0
    rr=np.hypot(xx,yy)
    annulus=(rr>=7)&(rr<=10)
    sky=annulus&good
    if not good[core].all() or sky.sum()<.8*annulus.sum():
        return None
    b=np.column_stack([np.ones(sky.sum()),xx[sky],yy[sky]])
    q=np.column_stack([np.ones(core.sum()),xx[core],yy[core]])
    s2=sigma[sky].astype(float)**2
    coeff=np.linalg.solve(b.T@(b/s2[:,None]),area[core]@q)@b.T/s2
    value=float(area[core]@data[core].astype(float)-coeff@data[sky])
    var=float(np.dot(area[core]**2,sigma[core].astype(float)**2)+np.dot(coeff**2,s2))
    if value<=0:
        return None
    return dict(rate=value/exptime,variance=var/exptime**2)


def frame(path,pam):
    with fits.open(path,memmap=False) as image:
        sci,=[h for h in image if h.name=="SCI" and h.header["CCDCHIP"]==2]
        x,y=(-sci.header[k] for k in ("LTV1","LTV2"))
        nx,ny=sci.header["NAXIS1"],sci.header["NAXIS2"]
        if min(x,y)<0 or not float(x).is_integer() or not float(y).is_integer():
            raise ValueError("Invalid detector offset")
        x,y=int(x),int(y)
        area=pam[y:y+ny,x:x+nx]
        wcs=WCS(sci.header,fobj=image)
        return wcs,sci.data*area,image["ERR",sci.ver].data*area,image["DQ",sci.ver].data,image[0].header["EXPTIME"]


def group(xy):
    x,y=xy
    return ((73856093*(int(x)//96))^(19349663*(int(y)//96)))%3


def design(coords,anchor):
    return np.column_stack((np.ones(len(coords)),(coords-anchor)/2048))


def affine_fit(coords,residus):
    anchor=np.median(coords,axis=0)
    design_matrix=design(coords,anchor)
    init=np.linalg.lstsq(design_matrix,residus,rcond=None)[0]
    def objective(coefficients):
        return ((design_matrix@coefficients.reshape(3,2)-residus)).ravel()
    fit=least_squares(objective,init.ravel(),loss="soft_l1",f_scale=.2)
    if not fit.success:
        raise ValueError("Affine fit failed")
    return anchor,fit.x.reshape(3,2)


def metrics(blocks,model):
    est,test=blocks[0],blocks[2]
    shift=float(np.median([r[model][0] for r in est]))
    y=np.array([r[model][0]-shift for r in test])
    std=np.array([r[model][1] for r in test])
    return dict(test=len(test),logZeroPoint=shift,medianAbsResidual=float(np.median(np.abs(y))),
                p90AbsResidual=float(np.percentile(np.abs(y),90)),
                nominalCovered=int(np.count_nonzero(np.abs(y)<=1.96*std)))


def pair(root,photos,p,binding,pam,aperture,previous,prior):
    i,j=p["input"],p["reference"]
    a,b=photos[i],photos[j]
    baseline=aperture["pair"](a,b,prior)
    if (baseline["matchedTest"]!=previous["matchedTest"] or
        not np.isclose(baseline["metrics"]["fractional"]["p90AbsResidual"],
                       previous["metrics"]["fractional"]["p90AbsResidual"],rtol=0,atol=1e-12)):
        raise ValueError("Changed v704 baseline")
    path_a,path_b=(root/binding[k] for k in (i,j))
    wcs,*data,exptime=frame(path_a,pam)
    with fits.open(path_b,memmap=False) as image:
        sci,=[h for h in image if h.name=="SCI" and h.header["CCDCHIP"]==2]
        ref=WCS(sci.header,fobj=image)
        aa,bb=a[1],b[1]
        ids=sorted(k for k in aa.keys()&bb.keys()
                   if aa[k][3]["fractional"] and bb[k][3]["fractional"])
        local,other=(np.array([cat[k][3]["xy"] for k in ids]) for cat in (aa,bb))
        transferred=wcs.all_world2pix(ref.all_pix2world(other,0),0,quiet=True)
    split=np.array([group(xy) for xy in other])
    est=split==0
    delta=local-transferred
    shift=np.median(delta[est],axis=0)
    anchor,coef=affine_fit(transferred[est],delta[est])
    positions={"wcs":transferred,"translated":transferred+shift,
               "affine":transferred+design(transferred,anchor)@coef}
    astrometry={}
    for name,q in positions.items():
        dist=np.linalg.norm((q-local)[split==2],axis=1)
        astrometry[name]=dict(medianPixels=float(np.median(dist)),p90Pixels=float(np.percentile(dist,90)))
    samples=[[],[],[]]
    for k,sid in enumerate(ids):
        inputs={"local":aa[sid][3]["fractional"]}
        for mode in METHODS[1:]:
            inputs[mode]=centre_measure(*data,positions[mode][k],exptime,aperture["fractions"])
        if not all(inputs.values()):
            continue
        r=bb[sid][3]["fractional"]
        row={}
        for m,v in inputs.items():
            value=float(np.log(v["rate"]/r["rate"]))
            error=float(np.sqrt(v["variance"]/v["rate"]**2+r["variance"]/r["rate"]**2))
            row[m]=(value,error)
        samples[split[k]].append(row)
    if min(len(samples[0]),len(samples[2]))<20:
        raise ValueError("Insufficient same-support fit")
    return dict(astrometry=astrometry,translationPixels=shift.tolist(),
                astrometricTrain=int(est.sum()),astrometricTest=int((split==2).sum()),
                matchedPhotometricTrain=len(samples[0]),matchedPhotometricTest=len(samples[2]),
                photometry={mode:metrics(samples,mode) for mode in METHODS})


def main(root):
    base=root/"BKL046-F656N-30Dor-apertura-frazionaria-v704"
    old=json.loads(pinned(base/"riscontro.json",REPORT))
    aperture=namespace(base/"apertura.py",APERTURE)
    v702=root/"BKL046-F656N-verifica-visite-30Dor-v702"
    env=namespace(v702/"verifica.py",aperture["ANALYSIS"])
    selector=namespace(v702/"seleziona.py",env["SELECTION"])
    prior=json.loads(pinned(v702/"riscontro.json",aperture["RESULT"]))
    proto=json.loads(pinned(v702/"protocollo.json",env["PROTOCOL"]))
    manifest=json.loads(pinned(v702/"ingressi.json",aperture["MANIFEST"]))
    bind={row["root"]:row["file"] for row in manifest}
    ns=namespace(root/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py",ENGINE)
    ns["FITS"]={row["root"]:(row["file"],row["sha256"]) for row in manifest}
    ns["photometry"]=aperture["photocall"](ns["photometry"])
    ids,tracks=selector["catalogue"](v702/"gaia-mast-response.json")
    pam=fits.getdata(ns["checked"](root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",PAM))
    photos={key:ns["load"](root,key,ids,tracks,pam) for key in sorted(bind)}
    results={}
    for p in proto["verificationPairs"]:
        name=p["name"]
        results[name]=pair(root,photos,p,bind,pam,aperture,old["results"][name],prior["results"][name])
    print(json.dumps(dict(schema="BKL046-30Dor-astrometric-transfer-v706",results=results,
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
