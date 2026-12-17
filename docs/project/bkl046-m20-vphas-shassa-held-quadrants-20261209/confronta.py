import csv
from collections import defaultdict
import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import astropy.units as u
import numpy as np


def pinned(path,want):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==want,path.name
    return path


def rank(v):
    seq=np.argsort(v,kind="stable")
    _,start,n=np.unique(v[seq],return_index=True,return_counts=True)
    ranks=np.empty(v.size)
    ranks[seq]=np.repeat(start+(n-1)/2,n)
    return ranks


def rho(x,y):
    a,b=rank(x),rank(y)
    if a.std()==0 or b.std()==0:
        return None
    return float(np.corrcoef(a,b)[0,1])


def samples(path, coords, chip, expected):
    acc=np.full(coords.size,np.nan)
    with fits.open(path) as hdus:
        for detector in hdus[1:]:
            c=int(detector.name.rsplit("#",1)[1])
            selected=(chip==c)&expected
            if not selected.any():
                continue
            x,y=WCS(detector.header).celestial.world_to_pixel(coords[selected])
            h,w=detector.shape
            assert np.all((x>=0)&(x<w-1)&(y>=0)&(y<h-1))
            ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
            tx,ty=x-ix,y-iy
            acc[selected]=sum(detector.data[iy+dy,ix+dx]*(tx if dx else 1-tx)*(ty if dy else 1-ty)
                              for dx,dy in ((0,0),(0,1),(1,0),(1,1)))
    assert np.array_equal(np.isfinite(acc),expected)
    return acc


def aggregate(x,y,shassa_ids,rayleigh,sx,sy,ha,red,chips,confidence,cutoff,policy):
    result=[]
    hist=defaultdict(list)
    for i,c in enumerate(shassa_ids):
        hist[c].append(i)
    for i,ix in sorted(hist.items()):
        ix=np.asarray(ix)
        accepted=ix[(confidence[ix]>=cutoff)&np.isfinite(ha[ix])&np.isfinite(red[ix])]
        if len(accepted)<policy["cellMinimumCommonSamples"] or len(accepted)/len(ix)<policy["cellMinimumCoverageFraction"]:
            continue
        sx0,sy0=sx[accepted],sy[accepted]
        sectors=(sx0>=0).astype(int)+2*(sy0>=0)
        if np.any(np.bincount(sectors,minlength=4)<policy["cellMinimumSamplesPerSubquadrant"]):
            continue
        pair=np.unique(chips[accepted],axis=0)
        if len(pair)!=1:
            continue
        east,north=map(float,(np.median(x[accepted])/450,np.median(y[accepted])/450))
        assert np.all(rayleigh[ix]==rayleigh[ix[0]])
        result.append(dict(pixel=int(i),pair=":".join(str(p) for p in pair[0]),support=len(accepted),
                           quadrant=int(east>=0)+2*int(north>=0),east=east,north=north,
                           ha=float(np.median(ha[accepted])),red=float(np.median(red[accepted])),
                           shassa=float(rayleigh[ix[0]])))
    return result


def compare(cells,policy):
    design=np.asarray([[1,c["east"],c["north"],c["red"],c["shassa"]] for c in cells],dtype=float).reshape(-1,5)
    y=np.asarray([c["ha"] for c in cells],dtype=float)
    results=[]
    for pair in sorted({c["pair"] for c in cells}):
        chip=np.array([c["pair"]==pair for c in cells])
        for q in range(4):
            training=chip&np.array([c["quadrant"]!=q for c in cells])
            test=chip&np.array([c["quadrant"]==q for c in cells])
            fold=dict(ccdPair=pair,quadrant=q,train=int(training.sum()),test=int(test.sum()))
            if fold["train"]<policy["minimumTrainingCells"] or fold["test"]<policy["minimumHeldoutCells"]:
                fold["status"]="INSUFFICIENT_SPATIAL_SUPPORT"
                results.append(fold)
                continue
            errors={}
            coeffs={}
            for n,label in ((3,"plane"),(4,"plane+r"),(5,"plane+r+SHASSA")):
                values=design[:,:n]
                coeff,_,dim,_=np.linalg.lstsq(values[training],y[training],rcond=None)
                if dim!=n:
                    break
                errors[label]=y[test]-values[test]@coeff
                coeffs[label]=[float(a) for a in coeff]
            if len(errors)!=3:
                fold["status"]="RANK_DEFICIENT"
            else:
                fold.update(status="EVALUATED",rmse={label:float(np.sqrt(np.mean(err**2))) for label,err in errors.items()},
                            comparisonCoefficient=coeffs["plane+r+SHASSA"][-1],
                            rankResidualVsShassa=rho(errors["plane+r"],design[test,4]))
            results.append(fold)
    return results


def main(root,work,out):
    base=root/"BKL046-M20-VPHAS-Centro-Catalografico-20261209"
    conf=root/"BKL046-M20-VPHAS-Confidenza-Centro-20261209"/"campioni.csv.gz"
    with gzip.open(pinned(conf,"748873203cd7a2a0e2c4a33c8b715e63549ddba96149115a0b4369e0bf75556a"),"rt",newline="") as stream:
        rows=[row for row in csv.DictReader(stream) if row["group"]=="field"]
    assert [int(r["gridIndex"]) for r in rows]==list(range(129**2))
    sky=SkyCoord([float(r["raDeg"]) for r in rows],[float(r["decDeg"]) for r in rows],unit="deg")
    axes=np.meshgrid(*[np.linspace(-450,450,129)]*2)
    x,y=[a.ravel() for a in axes]
    chips=np.array([[int(r[f"{role}_CCD"]) for role in ("ha","r")] for r in rows])
    confs=np.array([min(int(r[f"{role}_conf{i}"]) for role in ("ha","r") for i in ("00","01","10","11")) for r in rows])
    hs,rs=[np.asarray([r[role+"_fourFinite"]=="1" for r in rows]) for role in ("ha","r")]
    assert (hs&rs).sum()==15724
    ha=samples(pinned(base/"ha.fits","866efcbcba23e1d64eaee644152ea8c7312f1f11834ef940d71c2c0c5e24cd70"),sky,chips[:,0],hs)
    red=samples(pinned(base/"r.fits","afc855c5beb2978adc88f994cd494a90708e5b090f52871841fc38aea68f820c"),sky,chips[:,1],rs)
    path=root/"BKL046-M20-SHASSA-Centro-Catalografico-20261209"/"153.fl.fits.gz"
    with fits.open(pinned(path,"14fd0ae0f428cc5b40ad692101b293bae102dd4e1d0671e98be8cdd64768dfdf"),
                   memmap=False) as images:
        image,=images
        assert image.header["BUNIT"]=="dR"
        s,t=WCS(image.header).celestial.world_to_pixel(sky)
        ix,iy=np.floor(s+.5).astype(int),np.floor(t+.5).astype(int)
        h,w=image.shape
        assert np.all((ix>=0)&(ix<w)&(iy>=0)&(iy<h))
        intensity=image.data[iy,ix]/10
        assert np.isfinite(intensity).all() and (image.data[iy,ix]!=image.header["BLANK"]).all()
        shassa_ids=iy*w+ix
    policy=json.loads((work/"protocollo.json").read_bytes())
    thresholds={}
    for cutoff in policy["thresholds"]:
        cells=aggregate(x,y,shassa_ids,intensity,s-ix,t-iy,ha,red,chips,confs,cutoff,policy)
        fits_report=compare(cells,policy)
        evaluated=[fold for fold in fits_report if fold["status"]=="EVALUATED"]
        thresholds[str(cutoff)]=dict(cells=len(cells),cellsDetail=cells,folds=fits_report,evaluatedFolds=len(evaluated),
            improvedFolds=sum(f["rmse"]["plane+r+SHASSA"]<f["rmse"]["plane+r"] for f in evaluated),
            positiveCoefficientFolds=sum(f["comparisonCoefficient"]>0 for f in evaluated))
    report=dict(schema="BKL046_M20_VPHAS_SHASSA_MORPHOLOGY_V1",thresholds=thresholds,
                nativeShassaPixels=int(np.unique(shassa_ids).size),psfEquivalenceEstablished=False,
                absoluteCalibrationEstablished=False,nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,allow_nan=False,indent=2)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
