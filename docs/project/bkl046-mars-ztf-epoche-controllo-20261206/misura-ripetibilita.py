"""Measure registered aperture repeatability across the selected real ZTF epochs."""
from collections import Counter
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys
import warnings
from zipfile import ZipFile

from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
import numpy as np


PINS={
    "epoche.json":"44cd87e5df2350965561e309387263a7981580e4eae438d24ace44ed216dca5e",
    "stars":"178364c379e5344899dc420db3477287e31645e0c5598a38aefeb2e22c0f7009",
    "apertures":"e3ca695769f26ec0a0fc5571611a52537a2c5497e34052d1b418dee2be02ecc9",
    "Orion-dq.fits":"2320b273d3f6dfaadccdfdf33ffdcabfed81103a3ac113e30443ca0164f36f21",
    "M20-dq.fits":"6b6d4eb86e746543d13822e69c6bddb0688815dde748189aa263cc0ce9265753",
}
CLEAN=np.uint16(0xffff^2050)
HALF=12


def check(path,digest):
    with path.open("rb") as f:
        assert file_digest(f,"sha256").hexdigest()==digest,path
    return path


def read_epoch(photo,mask):
    h=fits.getheader(photo)
    raw=fits.getdata(photo).astype(float)
    dq=fits.getdata(mask).astype(np.uint16)
    assert raw.shape==dq.shape and h["EXPTIME"]==30
    return raw,dq,WCS(h).celestial,{k:h[k] for k in ("FILENAME","MAGZP","MAGZPRMS","SEEING","OBSJD")}


def image_stamp(data, xy, half):
    x,y=map(int,xy)
    assert half<=x<data.shape[1]-half and half<=y<data.shape[0]-half
    return data[y-half:y+half+1,x-half:x+half+1]


def centroid(data, dq, xy):
    x,y=np.rint(xy).astype(int)
    if not (HALF+5<=x<data.shape[1]-HALF-5 and HALF+5<=y<data.shape[0]-HALF-5):
        return None
    cols,rows=np.meshgrid(np.arange(x-4,x+5),np.arange(y-4,y+5))
    a=image_stamp(data,(x,y),4)
    d=image_stamp(dq,(x,y),4)
    valid=np.isfinite(a)&((d&CLEAN)==0)
    possible=valid&(np.hypot(cols-xy[0],rows-xy[1])<=3.1)
    if not np.any(possible):
        return None
    iy,ix=np.unravel_index(np.argmax(np.where(possible,a,-np.inf)),a.shape)
    px,py=int(cols[iy,ix]),int(rows[iy,ix])
    core=(abs(cols-px)<=1)&(abs(rows-py)<=1)
    if not np.all(valid[core]) or np.count_nonzero(valid&~core)<30:
        return None
    level=np.median(a[valid&~core])
    weights=np.where(core,np.maximum(a-level,0),0)
    if not np.isfinite(weights.sum()) or weights.sum()<=0:
        return None
    return np.array([px,py]),np.array([np.sum(weights*cols),np.sum(weights*rows)])/weights.sum()


def summarize(array):
    vector=np.asarray(array,dtype=float)
    return dict(n=len(vector),median=float(np.median(vector)),
                p90Abs=float(np.percentile(abs(vector),90)),p95Abs=float(np.percentile(abs(vector),95)))


def compare(ref,control,starlist,apertures):
    left,lmask,lwcs,lh=ref
    right,rmask,rwcs,rh=control
    zero_factor=10**(-.4*(rh["MAGZP"]-lh["MAGZP"]))
    results=[]
    rejects=Counter()
    for row in starlist:
        li=centroid(left,lmask,row["peak"])
        if li is None:
            rejects["reference_centroid"]+=1
            continue
        peak,lcenter=li
        world=lwcs.pixel_to_world(*lcenter)
        predicted=np.array(rwcs.world_to_pixel(world),dtype=float)
        if not np.all(np.isfinite(predicted)):
            rejects["nonfinite_wcs"]+=1
            continue
        ri=centroid(right,rmask,predicted)
        if ri is None:
            rejects["control_centroid_or_footprint"]+=1
            continue
        right_peak,rcenter=ri
        displacement=rcenter-predicted
        if np.linalg.norm(displacement)>2.0:
            rejects["centroid_offset"]+=1
            continue
        try:
            pair=apertures["paired_apertures"](
                image_stamp(left,peak,HALF),image_stamp(right,right_peak,HALF),
                image_stamp(lmask,peak,HALF),image_stamp(rmask,right_peak,HALF))
        except apertures["PairDomainError"] as error:
            rejects[str(error)]+=1
            continue
        results.append(dict(id=row["gaiaSource"],sector=row["sector"],displacementPixel=displacement.tolist(),
            rawRatios={k:float(v["treatedDn"]/v["referenceDn"]) for k,v in pair["flux"].items()},
            zeropointAdjusted={k:float(v["treatedDn"]/v["referenceDn"]*zero_factor-1) for k,v in pair["flux"].items()}))
    assert len({r["id"] for r in results})==len(results) and len(results)>=14
    assert len(results)+sum(rejects.values())==len(starlist)
    # Spatially disjoint checkerboard halves each predict the shift/ratio of the other half.
    folds=[]
    for group in (0,1):
        train=[row for row in results if sum(row["sector"])%2==group]
        test=[row for row in results if sum(row["sector"])%2!=group]
        if len(train)<5 or len(test)<5:
            continue
        shift=np.median([r["displacementPixel"] for r in train],axis=0)
        error=np.linalg.norm(np.array([r["displacementPixel"] for r in test])-shift,axis=1)
        flux={}
        for radius in ("3","7"):
            scale=float(np.median([r["rawRatios"][radius] for r in train]))
            flux[radius]=summarize([r["rawRatios"][radius]/scale-1 for r in test])
        folds.append(dict(trainingGroup=group,trainCount=len(train),testCount=len(test),shift=shift.tolist(),
                          registrationHoldout=summarize(error),fluxHoldout=flux))
    return dict(controlHeader=rh,referenceHeader=lh,reportedZeroPointFactor=zero_factor,
                measured=len(results),rejected=dict(sorted(rejects.items())),calibratedByHeader={
                radius:summarize([r["zeropointAdjusted"][radius] for r in results]) for radius in ("3","7")},
                spatialHoldout=folds,rows=results)


def main(root,directory,output):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    evidence=json.loads(check(directory/"epoche.json",PINS["epoche.json"]).read_bytes())
    cat=root/"BKL046-MARS-ZTF-SPFC-psfcat-v1.zip"
    code=root/"BKL046-MARS-ZTF-XP-fotometria-appaiata-20261204"/"misura.py"
    with ZipFile(check(cat,PINS["stars"])) as z:
        catalogue=json.loads(z.read("riscontro.json"))["results"]
    apertures=runpy.run_path(str(check(code,PINS["apertures"])))
    pins={r["name"]:r["sha256"] for r in evidence["publicFits"]}
    rows=[]
    for label,field in evidence["fields"].items():
        src=root/"BKL046-MARS-ZTF-coppia-continua-v1-input"
        photo=src/(label+"-sci.fits")
        masked=src/(label+"-dq.fits")
        ref=read_epoch(check(photo,field["reference"]["sourceFitsSha256"]),check(masked,PINS[masked.name]))
        incoming=directory/("ritagli" if label=="Orion" else "ritagli-m20")
        records=[]
        for item in field["products"]:
            epoch=read_epoch(*(check(incoming/f,pins[f]) for f in (item["image"],item["mask"])))
            records.append(compare(ref,epoch,catalogue[label]["records"],apertures))
        rows.append(dict(field=label,originalArchiveInfoBits=field["reference"]["catalogueInfoBits"],
                         controls=records))
    out=dict(schema="BKL046_MARS_ZTF_REAL_EPOCH_STELLAR_REPEATABILITY_V1",pins=PINS,
             pairedOnRelativeDetectorStamps=True,psfHomogenized=False,nativePixInsightExecution=False,
             registrationComparedInHeldOutDetectorSectors=True,approvalLimitsEstablished=False,fields=rows)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out,f,separators=(",",":"),allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
