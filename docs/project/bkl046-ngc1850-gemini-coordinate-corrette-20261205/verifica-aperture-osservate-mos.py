"""Read the illuminated slit pattern in the two original GMOS mirror acquisitions."""
import hashlib
import json
from pathlib import Path
import re
import sys
import warnings

root,runtime,out=map(Path,sys.argv[1:])
h=root.parent
sys.path[:0]=[str(runtime),str(h/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy")]
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
from scipy.ndimage import find_objects,label,uniform_filter

warnings.filterwarnings("ignore",category=FITSFixedWarning)

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def verified(filename,digest):
    p=root/filename
    if sha(p)!=digest:
        raise ValueError(f"{filename}: archive bytes mismatch")
    return p

def section(text):
    x0,x1,y0,y1=map(int,re.findall(r"\d+",text))
    return slice(y0-1,y1),slice(x0-1,x1)

def corrected(hdu):
    yy,xx=section(hdu.header["DATASEC"])
    by,bx=section(hdu.header["BIASSEC"])
    assert yy==by
    raw=hdu.data
    return np.asarray(raw[yy,xx],dtype=np.float32)-np.median(raw[by,bx],axis=1).astype(np.float32)[:,None]

targets={"617":SkyCoord(77.16855186683,-68.76546284541,unit="deg"),
         "61":SkyCoord(77.16619975233,-68.76509184647,unit="deg")}
solution=root/"astrometria-acquisizione-mos-r400.json"
diagnostics=json.loads(solution.read_bytes())["fits"]
corrections=[("nominal",0.,0.)]+[(str(d["extension"]),*d["eastNorthAtTargetArcsec"]) for d in diagnostics]
mdf=verified("gs2012-mask-cadc-mdf.response","01b1c60cf7756719bbb4390d7e2595959a3696acae44ea1f270b8bb4a928de37")
verified("gs2012-mask-canfar-mdf.response",sha(mdf))
science=verified("S20121209S0054.fits","d8f165e11feb5d1a5a81861c37472e88e1a72e67025241ef4b1104cb3eaa4ee2")
with fits.open(science,memmap=False) as ff:
    h_sc=ff[0].header
with fits.open(mdf,memmap=False) as ff:
    d=ff["MDF"].data
    h_mdf=ff["MDF"].header
    if len(d)!=46 or d["RA"].min()<=0 or h_mdf["TUNIT2"].upper()!="H":
        raise ValueError("Unexpected mask table")
    centers=SkyCoord(d["RA"]*15,d["DEC"],unit="deg")
    half_diag=.5*np.hypot(d["slitsize_x"],d["slitsize_y"])+np.hypot(d["slitpos_x"],d["slitpos_y"])
    mask_stats={id:float(np.min(target.separation(centers).arcsec-half_diag)) for id,target in targets.items()}
    descriptor={"sha256":sha(mdf),"slits":len(d),"designPositionAngle":h_mdf["MASK_PA"],
                "exposurePositionAngle":h_sc["PA"],"designOnlyMinBoundArcsec":mask_stats}

frames=[
    ("S20121209S0048.fits","18a577ab0888a786a46a6fff3f6a04854c4a42cd3d1b74bb090d74727c466085"),
    ("S20121209S0049.fits","e715bf78cd0ac5d65c8de36523ff14cf1c519e56fb7a30980e9110f81ccb29b7")]
results=[]
for file,digest in frames:
    p=verified(file,digest)
    hits=[]
    local=[]
    objects=[]
    with fits.open(p,memmap=False) as ff:
        primary=ff[0].header
        if any(primary[k]!=h_sc[k] for k in ("MASKNAME","MASKID","PA")) or primary["GRATING"]!="MIRROR":
            raise ValueError("Detector shows a different mask")
        difference={k:float(primary[k]-h_sc[k]) for k in ("POFFSET","QOFFSET","DTAX","DTAY","PA")}
        for amp,hdu in enumerate(ff[1:],1):
            wcs=WCS(hdu.header,naxis=2)
            pic=corrected(hdu)
            sm=uniform_filter(pic,size=9)
            base=float(np.median(sm[::6,::6]))
            yy,xx=section(hdu.header["DATASEC"])
            predicted={}
            for id,target in targets.items():
                for kind,east,north in corrections:
                    t=target.spherical_offsets_by(east*u.arcsec,north*u.arcsec)
                    x,y=map(float,wcs.world_to_pixel(t))
                    predicted[(id,kind)]=(x-xx.start,y-yy.start)
            for threshold in (6.,10.,15.):
                classes,count=label(sm>base+threshold)
                areas=np.bincount(classes.ravel())
                objects_on_detector=find_objects(classes)
                admitted=[]
                for name,box in enumerate(objects_on_detector,1):
                    if box is None or areas[name]<70:
                        continue
                    a,b=box
                    if a.stop-a.start<6 or b.stop-b.start<6 or max(a.stop-a.start,b.stop-b.start)>150:
                        continue
                    admitted.append((name,box))
                objects.append({"extension":amp,"thresholdAboveMedianAdu":threshold,"components":len(admitted)})
                for key,(x,y) in predicted.items():
                    id,kind=key
                    separation=[]
                    for name,(a,b) in admitted:
                        coords=np.nonzero(classes[a,b]==name)
                        distance=np.hypot((coords[0]+a.start)-y,(coords[1]+b.start)-x)
                        separation.append(float(np.min(distance)))
                    scale=3600*float(np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix))))
                    hits.append({"id":id,"correction":kind,"extension":amp,"thresholdAboveMedianAdu":threshold,
                                 "nearestComponentArcsec":min(separation)*scale if separation else None})
                    if threshold==10. and 130<x<pic.shape[1]-130 and 130<y<pic.shape[0]-130:
                        integer=(round(y),round(x))
                        a,b=integer
                        patch=sm[a-120:a+121,b-120:b+121]
                        local.append({"id":id,"correction":kind,"extension":amp,"sampleRadiusArcsec":120*scale,
                                      "maxAboveMedianAdu":float(np.max(patch)-base),"local90AboveMedianAdu":float(np.percentile(patch,90)-base),
                                      "medianAdu":base})
    summary={id:min(x["nearestComponentArcsec"] for x in hits if x["id"]==id and x["nearestComponentArcsec"] is not None)
             for id in targets}
    report={"file":file,"sha256":digest,"acquisitionMinusScience":difference,"observedOpeningCounts":objects,
            "nearestDetectedOpeningArcsec":summary,"targetPatches":local,"allDistances":hits}
    results.append(report)
    print(file,summary,local,flush=True)
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"scope":"Rectangular components in measured mask-in acquisitions, checked against sky positions and the R400 exposure configuration",
               "referenceAstrometrySha256":sha(solution),"scienceSha256":sha(science),"mask":descriptor,
               "results":results},f,indent=2,sort_keys=True)
    f.write("\n")

