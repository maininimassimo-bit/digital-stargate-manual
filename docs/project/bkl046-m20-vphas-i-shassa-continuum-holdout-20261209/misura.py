from collections import defaultdict
import csv
from hashlib import file_digest
import gzip
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np


def pinned(path,want):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==want,path.name
    return path


def rows(path):
    with gzip.open(path,"rt",newline="") as stream:
        records=[r for r in csv.DictReader(stream) if r["group"]=="field"]
    assert [int(r["gridIndex"]) for r in records]==list(range(129**2))
    return records


def aggregate(data, ids, sx, sy, x, y, confidence, chips, cutoff, p):
    assigned=defaultdict(list)
    for i,key in enumerate(ids):
        assigned[key].append(i)
    output=[]
    for key,ix in sorted(assigned.items()):
        ix=np.asarray(ix)
        selected=ix[(confidence[ix]>=cutoff)&np.isfinite(data[ix]).all(axis=1)]
        if len(selected)<p["cellMinimumCommonSamples"] or len(selected)/len(ix)<p["cellMinimumCoverageFraction"]:
            continue
        quads=(sx[selected]>=0).astype(int)+2*(sy[selected]>=0)
        if np.any(np.bincount(quads,minlength=4)<p["cellMinimumSamplesPerSubquadrant"]):
            continue
        det=np.unique(chips[selected],axis=0)
        if len(det)!=1:
            continue
        east,north=map(float,(np.median(x[selected])/450,np.median(y[selected])/450))
        assert np.all(data[ix,-1]==data[ix[0],-1])
        ha,r,i,s=map(float,np.median(data[selected],axis=0))
        output.append(dict(pixel=int(key),detectors=":".join(str(c) for c in det[0]),
                           quadrant=int(east>=0)+2*int(north>=0),east=east,north=north,
                           ha=ha,r=r,i=i,shassa=s,commonSamples=len(selected)))
    return output


def assess(cells,width,radius,p):
    models=([0,1,2,3],[0,1,2,3,4],[0,1,2,3,5],[0,1,2,3,4,5])
    x=np.asarray([[1,c["east"],c["north"],c["r"],c["i"],c["shassa"]] for c in cells],dtype=float).reshape(-1,6)
    y=np.asarray([c["ha"] for c in cells])
    pix=np.asarray([c["pixel"] for c in cells],dtype=int)
    xy=np.column_stack((pix%width,pix//width))
    quads=np.asarray([c["quadrant"] for c in cells],dtype=int)
    out=[]
    for key in sorted({c["detectors"] for c in cells}):
        chip=np.fromiter((c["detectors"]==key for c in cells),bool)
        for q in range(4):
            test=chip&(quads==q)
            initial=chip&~test
            train=initial.copy()
            if test.any():
                distance=np.abs(xy[:,None,:]-xy[test][None,:,:]).max(axis=2).min(axis=1)
                train &= distance>radius
            row=dict(detectors=key,quadrant=q,train=int(train.sum()),test=int(test.sum()),
                     removedByGuard=int(initial.sum()-train.sum()))
            if row["train"]<p["minimumTrainingCells"] or row["test"]<p["minimumHeldoutCells"]:
                row["status"]="INSUFFICIENT_SPATIAL_SUPPORT"
            else:
                rms={}
                coef={}
                for cols,label in zip(models,p["models"],strict=True):
                    matrix=x[:,cols]
                    fit,_,rank,_=np.linalg.lstsq(matrix[train],y[train],rcond=None)
                    if rank!=len(cols):
                        break
                    rms[label]=float(np.sqrt(np.mean((y[test]-matrix[test]@fit)**2)))
                    coef[label]=[float(a) for a in fit]
                if len(rms)!=len(models):
                    row["status"]="RANK_DEFICIENT"
                else:
                    row.update(status="EVALUATED",rmse=rms,coefficients=coef,
                               iImprovement=1-rms["plane+r+i"]/rms["plane+r"],
                               shassaAfterIImprovement=1-rms["plane+r+i+SHASSA"]/rms["plane+r+i"],
                               iAfterShassaImprovement=1-rms["plane+r+i+SHASSA"]/rms["plane+r+SHASSA"])
            out.append(row)
    ok=[row for row in out if row["status"]=="EVALUATED"]
    def summary(field):
        ns=[row[field] for row in ok]
        return dict(improved=sum(v>0 for v in ns),median=float(np.median(ns)) if ns else None)
    return dict(evaluated=len(ok),i=summary("iImprovement"),shassaAfterI=summary("shassaAfterIImprovement"),
                iAfterShassa=summary("iAfterShassaImprovement"),folds=out)


def main(root,work,out):
    base=root/"BKL046-M20-VPHAS-Centro-Catalografico-20261209"
    morph=root/"BKL046-M20-VPHAS-SHASSA-Morfologia-20261209"
    helper=runpy.run_path(str(pinned(morph/"confronta.py","8add181951e8eb754a2100b0249058b837e3f20909cddda53a285c15d06d7ae8")))
    conf=root/"BKL046-M20-VPHAS-Confidenza-Centro-20261209"
    infrared=root/"BKL046-M20-VPHAS-i-Centro-Catalografico-20261209"
    ab=rows(pinned(conf/"campioni.csv.gz","748873203cd7a2a0e2c4a33c8b715e63549ddba96149115a0b4369e0bf75556a"))
    c=rows(pinned(infrared/"riscontro.csv.gz","5e27a2cb7e931d6e0a60b03085f2529df2ebe1da55c1930f60ca09bc16f966f7"))
    sky=SkyCoord([float(r["raDeg"]) for r in ab],[float(r["decDeg"]) for r in ab],unit="deg")
    science=(
        (pinned(base/"ha.fits","866efcbcba23e1d64eaee644152ea8c7312f1f11834ef940d71c2c0c5e24cd70"),
         [int(r["ha_CCD"]) for r in ab],[r["ha_fourFinite"]=="1" for r in ab]),
        (pinned(base/"r.fits","afc855c5beb2978adc88f994cd494a90708e5b090f52871841fc38aea68f820c"),
         [int(r["r_CCD"]) for r in ab],[r["r_fourFinite"]=="1" for r in ab]),
        (pinned(infrared/"iCut.fits","c9715c1310a05db701472dd3df7da2b23979216dab6e54fe44dccab8fcd0e880"),
         [int(r["ccd"]) for r in c],[r["fourFinite"]=="1" for r in c]))
    values=[helper["samples"](path,sky,np.asarray(chip),np.asarray(valid)) for path,chip,valid in science]
    chips=np.column_stack([entry[1] for entry in science])
    confidence=np.array([min(*(int(r[f"{role}_conf{i}"]) for role in ("ha","r") for i in ("00","01","10","11")),
                             *(int(s[f"conf{i}"]) for i in ("00","01","10","11"))) for r,s in zip(ab,c,strict=True)])
    assert int(((confidence>=90)&np.isfinite(np.column_stack(values)).all(axis=1)).sum())==11315
    shassa=root/"BKL046-M20-SHASSA-Centro-Catalografico-20261209"/"153.fl.fits.gz"
    with fits.open(pinned(shassa,"14fd0ae0f428cc5b40ad692101b293bae102dd4e1d0671e98be8cdd64768dfdf"),memmap=False) as images:
        image,=images
        h,w=image.shape
        assert image.header["BUNIT"]=="dR"
        s,t=WCS(image.header).celestial.world_to_pixel(sky)
        ix,iy=np.floor(s+.5).astype(int),np.floor(t+.5).astype(int)
        assert np.all((ix>=0)&(ix<w)&(iy>=0)&(iy<h))
        intensity=image.data[iy,ix]/10
        assert np.isfinite(intensity).all() and (image.data[iy,ix]!=image.header["BLANK"]).all()
    ids=iy*w+ix
    data=np.column_stack([*values,intensity])
    x,y=[a.ravel() for a in np.meshgrid(*[np.linspace(-450,450,129)]*2)]
    p=json.loads((work/"protocollo.json").read_bytes())
    thresholds={}
    for cutoff in p["thresholds"]:
        cells=aggregate(data,ids,s-ix,t-iy,x,y,confidence,chips,cutoff,p)
        thresholds[str(cutoff)]=dict(cells=len(cells),cellValues=cells,
                     byGuard={str(g):assess(cells,w,g,p) for g in p["guardRadiiNativePixels"]})
    report=dict(schema="BKL046_M20_VPHAS_COLOR_SHASSA_RESULT_V1",thresholds=thresholds,
                primary=dict(threshold=p["primaryThreshold"],guard=p["primaryGuardNativePixels"]),
                absoluteContinuumQualified=False,psfEquivalenceEstablished=False,nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,allow_nan=False,indent=2)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
