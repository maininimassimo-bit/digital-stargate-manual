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
    return records


def matrix(records, confidence):
    order=("ha","r","i")
    assert [int(r["gridIndex"]) for r in records]==list(range(129**2))
    values=np.asarray([[float(r[role+"Value"]) if r[role+"Value"] else np.nan for role in order] for r in records])
    levels=np.asarray([min(int(r[role+"Min"]) for role in order) for r in records])
    assert np.all(levels<=confidence)
    return values,levels


def main(root,work,out):
    base=root/"BKL046-M20-VPHAS-Centro-Catalografico-20261209"
    morph=root/"BKL046-M20-VPHAS-SHASSA-Morfologia-20261209"
    predictor=root/"BKL046-M20-VPHAS-i-Continuita-SHASSA-20261209"
    helpers=runpy.run_path(str(pinned(predictor/"misura.py","a6e880b0df9de14bb3e0c3067da1552d0836515741c483ab8bb29a43226bc8ae")))
    sampler=runpy.run_path(str(pinned(morph/"confronta.py","8add181951e8eb754a2100b0249058b837e3f20909cddda53a285c15d06d7ae8")))["samples"]
    conf=root/"BKL046-M20-VPHAS-Confidenza-Centro-20261209"
    infrared=root/"BKL046-M20-VPHAS-i-Centro-Catalografico-20261209"
    psf=root/"BKL046-M20-VPHAS-PSF-Tripla-20261209"
    ab=rows(pinned(conf/"campioni.csv.gz","748873203cd7a2a0e2c4a33c8b715e63549ddba96149115a0b4369e0bf75556a"))
    c=rows(pinned(infrared/"riscontro.csv.gz","5e27a2cb7e931d6e0a60b03085f2529df2ebe1da55c1930f60ca09bc16f966f7"))
    rr=rows(pinned(psf/"riscontro.csv.gz","9c664f8bf0d9b31b57894956c884f7bf660ea44f534df026c23e118b9b8df915"))
    assert [int(r["gridIndex"]) for r in ab]==[int(r["gridIndex"]) for r in c]==list(range(129**2))
    sky=SkyCoord([float(r["raDeg"]) for r in ab],[float(r["decDeg"]) for r in ab],unit="deg")
    science=(
        (pinned(base/"ha.fits","866efcbcba23e1d64eaee644152ea8c7312f1f11834ef940d71c2c0c5e24cd70"),
         [int(r["ha_CCD"]) for r in ab],[r["ha_fourFinite"]=="1" for r in ab]),
        (pinned(base/"r.fits","afc855c5beb2978adc88f994cd494a90708e5b090f52871841fc38aea68f820c"),
         [int(r["r_CCD"]) for r in ab],[r["r_fourFinite"]=="1" for r in ab]),
        (pinned(infrared/"iCut.fits","c9715c1310a05db701472dd3df7da2b23979216dab6e54fe44dccab8fcd0e880"),
         [int(r["ccd"]) for r in c],[r["fourFinite"]=="1" for r in c]))
    original=np.column_stack([sampler(path,sky,np.asarray(chip),np.asarray(valid)) for path,chip,valid in science])
    chips=np.column_stack([entry[1] for entry in science])
    conf0=np.array([min(*(int(r[f"{role}_conf{i}"]) for role in ("ha","r") for i in ("00","01","10","11")),
                        *(int(s[f"conf{i}"]) for i in ("00","01","10","11"))) for r,s in zip(ab,c,strict=True)])
    other=[matrix([r for r in rr if r["target"]==t],conf0) for t in ("2.0","3.0")]
    arm_values=[original,*[r[0] for r in other]]
    known=np.logical_and.reduce([np.isfinite(available).all(axis=1) for available in arm_values])
    confidence=np.minimum.reduce([conf0,*[r[1] for r in other]])
    confidence[~known]=-1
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
    x,y=[a.ravel() for a in np.meshgrid(*[np.linspace(-450,450,129)]*2)]
    p=json.loads((work/"protocollo.json").read_bytes())
    thresholds={}
    for cutoff in p["thresholds"]:
        control=None
        arms={}
        for name,values in zip(("original","2arcsec","3arcsec"),arm_values,strict=True):
            cells=helpers["aggregate"](np.column_stack([values,intensity]),ids,s-ix,t-iy,x,y,confidence,chips,cutoff,p)
            geometry=[{k:v for k,v in cell.items() if k not in ("ha","r","i")} for cell in cells]
            if control is None:
                control=geometry
            else:
                assert control==geometry
            arms[name]=dict(cells=len(cells),cellValues=cells,
                     byGuard={str(g):helpers["assess"](cells,w,g,p) for g in p["guardRadiiNativePixels"]})
        baseline=arms["original"]["byGuard"]
        for name,arm in arms.items():
            for radius,counts in arm["byGuard"].items():
                assert [{k:f[k] for k in ("detectors","quadrant","train","test","status")} for f in counts["folds"]]==[
                         {k:f[k] for k in ("detectors","quadrant","train","test","status")} for f in baseline[radius]["folds"]]
        thresholds[str(cutoff)]=dict(sharedGridSamples=int((confidence>=cutoff).sum()),arms=arms)
    report=dict(schema="BKL046_M20_MATCHED_PSF_MORPHOLOGY_RESULT_V1",thresholds=thresholds,
                identicalCellSetAndFolds=True,physicalContinuumSeparated=False,psfEquivalenceEstablished=False,
                scientificClosures=0,nativeExecutions=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,allow_nan=False,indent=2)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
