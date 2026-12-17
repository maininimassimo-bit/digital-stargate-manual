"""Compare scale-only and relative-noise-floor intervals on held-out detector blocks."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

ENGINE="bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50"
REPORT="bc8a0d50cd4d0b6ccf3cd950d76b8a36fb54adef9d1f2f2a64bc6be6f5331541"
PAM="a5738b6cad94ac6fa69aa38c8f610808454464762be9a84d9bac795a3f974b14"
MEDIAN_NORMAL=.6744897501960817


def checked(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def groups(first,last):
    a,b=first[1],last[1]
    pool=[[],[],[]]
    for sid in sorted(a.keys()&b.keys()):
        if 3 not in a[sid] or 3 not in b[sid]:
            continue
        u,v=a[sid][3],b[sid][3]
        x,y=v["xy"]
        block=(int(x)//96,int(y)//96)
        z=(73856093*block[0])^(19349663*block[1])
        delta=float(np.log(u["rate"]/v["rate"]))
        diag=float(np.sqrt(u["variance"]/u["rate"]**2+v["variance"]/v["rate"]**2))
        pool[z%3].append(dict(source=sid,block=block,residual=delta,diag=diag))
    return pool


def arrays(rows,centre):
    y=np.array([r["residual"]-centre for r in rows])
    err=np.array([r["diag"] for r in rows])
    return y,err


def fit_floor(y,err):
    def ratio(tau):
        return float(np.median(np.abs(y)/np.hypot(err,tau)))
    if ratio(0)<=MEDIAN_NORMAL:
        return 0.
    lo,hi=0.,max(np.abs(y))/MEDIAN_NORMAL
    for _ in range(64):
        mid=(lo+hi)/2
        if ratio(mid)>MEDIAN_NORMAL:
            lo=mid
        else:
            hi=mid
    return (lo+hi)/2


def calibrate(rows,centre,floor):
    y,s=arrays(rows,centre)
    scores=np.sort(np.abs(y)/np.hypot(s,floor))
    i=int(np.ceil(.95*(len(scores)+1)))-1
    if i>=len(scores):
        raise ValueError("Insufficient calibration")
    return float(scores[i])


def performance(rows,centre,floor,mult):
    y,s=arrays(rows,centre)
    limit=mult*np.hypot(s,floor)
    diff=np.abs(y)-limit
    return dict(n=len(rows),covered=int(np.count_nonzero(diff<=0)),
                medianHalfWidthLogFlux=float(np.median(limit)),
                p90HalfWidthLogFlux=float(np.percentile(limit,90)),
                meanIntervalScoreLogFlux=float(np.mean(2*limit+40*np.maximum(diff,0))))


def model(first,last,prior):
    train,cal,test=groups(first,last)
    if [len(g) for g in (train,cal,test)]!=[prior["controls"],prior["calibration"],prior["test"]]:
        raise ValueError("Changed v699 support")
    centre=float(np.median([r["residual"] for r in train]))
    y,s=arrays(train,centre)
    floor=fit_floor(y,s)
    scalar=calibrate(cal,centre,0)
    if not np.isclose(scalar,prior["calibrationMultiplier"],rtol=1e-12,atol=0):
        raise ValueError("Changed v699 calibration")
    q=calibrate(cal,centre,floor)
    base=performance(test,centre,0,scalar)
    if base["covered"]!=prior["testScores"]["calibrated"]["count"]:
        raise ValueError("Changed v699 coverage")
    alternative=performance(test,centre,floor,q)
    return dict(zeroPoint=centre,floorLogFlux=floor,floorMultiplier=q,scalarMultiplier=scalar,
                scalar=base,relativeFloor=alternative),test


def main(root):
    parent=root/"BKL046-NGC1850-F656N-flussi-ripetuti-v699"
    ns=dict(__name__="v699",np=np,fits=fits,WCS=WCS,Time=Time)
    exec(compile(checked(parent/"misura-flussi.py",ENGINE),"v699/misura-flussi.py","exec"),ns)
    prior=json.loads(checked(parent/"riscontro.json",REPORT))
    cat=root/"BKL046-SPCC-WFC3-conteggi-v667/ngc1850-gaia-asu.tsv"
    ids,stars=ns["catalogue"](cat)
    pam=fits.getdata(ns["checked"](root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",PAM))
    labels=("2015-a","2015-b")
    ref=ns["load"](root,"2015-c",ids,stars,pam)
    results,verification={},{}
    for label in labels:
        data=ns["load"](root,label,ids,stars,pam)
        results[label],verification[label]=model(data,ref,prior["comparisons"][label]["3"])
    transfer={}
    for source,dest in (labels,labels[::-1]):
        trained=results[source]
        offset=results[dest]["zeroPoint"]
        transfer[f"{source}_to_{dest}"]=dict(
            scalar=performance(verification[dest],offset,0,trained["scalarMultiplier"]),
            relativeFloor=performance(verification[dest],offset,trained["floorLogFlux"],trained["floorMultiplier"]))
    joint=len({r["source"] for r in verification[labels[0]]}&{r["source"] for r in verification[labels[1]]})
    print(json.dumps(dict(schema="BKL046-F656N-relative-uncertainty-v700",
                          reference="2015-c",sharedVerificationSources=joint,
                          withinPair=results,transfer=transfer,scientificClosures=0),
                     indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]))
