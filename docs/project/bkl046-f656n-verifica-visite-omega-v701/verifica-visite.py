"""Apply frozen NGC 1850 uncertainty models to external F656N pairs."""
import hashlib
import json
from pathlib import Path
import sys
import warnings

PROTOCOL="5d39722c65ea3f7802e38b3265de37adca25b5f4a7a62f9a997ae1972c25d3a7"
ENGINE699="bd7d62f868ae30fe90f17fa3df8c9595c8a013958a25c49dd3370d6a8abaad50"
REPORT700="5f5638c53db0eacf93eadcbc870de2621d2876dd249167566ad7ecd51c0b1984"
GAIA="77de0173373ada7caf9688aa03dd20f0f7c7b2b3e0161d5c6a8caff97d2f8965"
PAM="a5738b6cad94ac6fa69aa38c8f610808454464762be9a84d9bac795a3f974b14"


def checked(path,pin):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=pin:
            raise ValueError(f"Hash mismatch: {path.name}")
    return path


def catalogue(path):
    ids=[]
    values=[]
    for line in checked(path,GAIA).read_text(encoding="utf-8").splitlines():
        terms=line.split("\t")
        sid=terms[0].strip()
        if not sid.isdecimal():
            continue
        ids.append(sid)
        values.append([float(x) if x.strip() else np.nan for x in terms[1:7]])
    tracks=np.array(values)
    ra,dec=np.deg2rad(tracks[:,:2].T)
    positions=np.column_stack((np.cos(dec)*np.cos(ra),np.cos(dec)*np.sin(ra),np.sin(dec)))
    tree=cKDTree(positions)
    valid=np.isfinite(tracks).all(axis=1)&(tracks[:,4]>=14)&(tracks[:,4]<=20)&(tracks[:,5]<=1.4)
    threshold=2*np.sin(np.deg2rad(.7/3600)/2)
    selected=[]
    for i in np.flatnonzero(valid):
        neighbours=tree.query_ball_point(positions[i],threshold)
        if not any(j!=i and tracks[j,4]<=tracks[i,4]+2.5 for j in neighbours):
            selected.append(i)
    return [ids[i] for i in selected],tracks[selected]


def fit_groups(first,last):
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


def performance(rows,centre,floor,mult):
    y=np.array([r["residual"]-centre for r in rows])
    err=np.array([r["diag"] for r in rows])
    interval=mult*np.hypot(err,floor)
    outside=np.abs(y)-interval
    return dict(n=len(rows),covered=int(np.count_nonzero(outside<=0)),
                medianHalfWidthLogFlux=float(np.median(interval)),
                p90HalfWidthLogFlux=float(np.percentile(interval,90)),
                meanIntervalScoreLogFlux=float(np.mean(2*interval+40*np.maximum(outside,0))))


def compare(measured,pair,prior,limit):
    train,reserved,test=fit_groups(measured[pair["input"]],measured[pair["reference"]])
    output=dict(estimateCount=len(train),reservedCount=len(reserved),testCount=len(test),
                testBlockCount=len({row["block"] for row in test}))
    if min(len(train),len(test))<limit:
        return dict(status="INSUFFICIENT_SAMPLE",**output)
    centre=float(np.median([r["residual"] for r in train]))
    fits_result={"nominalDiagonal":performance(test,centre,0,1.96)}
    for label,v in prior.items():
        fits_result[label]=dict(
            scalar=performance(test,centre,0,v["scalarMultiplier"]),
            relativeFloor=performance(test,centre,v["floorLogFlux"],v["floorMultiplier"]))
    return dict(status="MEASURED",**output,zeroPoint=centre,scores=fits_result,
                verificationRows=test)


def main(root,work):
    proto=json.loads(checked(work/"protocollo.json",PROTOCOL).read_bytes())
    prior=json.loads(checked(root/"BKL046-NGC1850-F656N-incertezza-relativa-v700/riscontro.json",REPORT700).read_bytes())
    manifest_path=work/"ingressi.json"
    manifest=json.loads(manifest_path.read_bytes())
    inputs={row["root"]:(row["file"],row["sha256"]) for row in manifest}
    expected={name for p in proto["verificationPairs"] for name in (p["input"],p["reference"])}
    if set(inputs)!=expected or len(manifest)!=len(expected):
        raise ValueError("Unexpected input set")
    ns=dict(__name__="v699",np=np,fits=fits,WCS=WCS,Time=Time)
    engine=checked(root/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py",ENGINE699)
    exec(compile(engine.read_bytes(),"v699/misura-flussi.py","exec"),ns)
    ns["FITS"]=inputs
    paths={row["root"]:row for row in manifest}
    for pair in proto["verificationPairs"]:
        for name,prog,date in zip((pair["input"],pair["reference"]),pair["programs"],pair["days"],strict=True):
            row=paths[name]
            path=checked(root/row["file"],row["sha256"])
            if path.stat().st_size!=row["bytes"]:
                raise ValueError(f"Size mismatch: {name}")
            header=fits.getheader(path)
            if (header["ROOTNAME"].lower()!=name or header["PROPOSID"]!=prog or header["DATE-OBS"]!=date
                or header["PCTECORR"]!="COMPLETE" or header["EXPTIME"]!=350 or header["SUBARRAY"]):
                raise ValueError(f"Unexpected exposure metadata: {name}")
    pam=fits.getdata(checked(root/"BKL046-SPCC-NGC1850-fotometria-v669/UVIS2wfc3_map.fits",PAM))
    ids,stars=catalogue(root/"BKL046-SPCC-WFC3-conteggi-v667/omegacen-gaia-asu.tsv")
    measured={name:ns["load"](root,name,ids,stars,pam) for name in sorted(inputs)}
    results={p["name"]:compare(measured,p,prior["withinPair"],proto["minPerEstimationAndTest"])
             for p in proto["verificationPairs"]}
    print(json.dumps(dict(schema="BKL046-F656N-Omega-external-validation-v701",
                          protocolSha256=PROTOCOL,manifestSha256=hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
                          candidateStars=len(ids),
                          eligibleAt3PixelsByExposure={k:sum(3 in m for m in v[1].values()) for k,v in measured.items()},
                          results=results,scientificClosures=0),
                     indent=2,allow_nan=False))


if __name__=="__main__":
    sys.path.insert(0,sys.argv[3])
    import numpy as np
    from astropy.io import fits
    from astropy.time import Time
    from astropy.wcs import FITSFixedWarning,WCS
    from scipy.spatial import cKDTree
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    main(Path(sys.argv[1]),Path(sys.argv[2]))
