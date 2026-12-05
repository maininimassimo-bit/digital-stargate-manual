"""Tie the 2012 Gemini mask acquisition to catalogued HST astrometry."""
import csv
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
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree

warnings.filterwarnings("ignore",category=FITSFixedWarning)

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def sect(text):
    x0,x1,y0,y1=map(int,re.findall(r"\d+",text))
    return slice(y0-1,y1),slice(x0-1,x1)

def image(hdu):
    raw=hdu.data
    yy,xx=sect(hdu.header["DATASEC"])
    by,bx=sect(hdu.header["BIASSEC"])
    if yy!=by:
        raise ValueError("Unexpected overscan rows")
    return np.asarray(raw[yy,xx],dtype=float)-np.median(raw[by,bx],axis=1)[:,None]

target=SkyCoord(77.16855186683,-68.76546284541,unit="deg")
cat_path=root/"catalogo-kamann-75arcsec.tsv"
if sha(cat_path)!="b7cc48c6f235b165619059d8e73e957760a4b94ec62174128c867b393c0ada49":
    raise ValueError("Unexpected astrometric catalog")
raw=[row for row in cat_path.read_text(encoding="utf-8").splitlines() if row and not row.startswith("#")]
cat=[r for r in csv.DictReader(raw,delimiter="\t") if r["Id"].strip().isdigit() and r["F814w"].strip() and float(r["F814w"])<19]
cat.sort(key=lambda r:float(r["F814w"]))
sky=SkyCoord([float(r["RAJ2000"]) for r in cat],[float(r["DEJ2000"]) for r in cat],unit="deg",frame="fk5").icrs
influence=target.separation(sky).arcsec
if len(cat)<30:
    raise ValueError("Too few astrometric candidates")
opened=root/"S20121209S0047.fits"
results=[]
with fits.open(opened,memmap=False) as ff:
    if ff[0].header["MASKNAME"].strip().lower() not in ("none","open"):
        raise ValueError("Unmasked acquisition identity differs")
    for n,hdu in enumerate(ff[1:],1):
        header=hdu.header
        wcs=WCS(header,naxis=2)
        x,y=wcs.world_to_pixel(sky)
        xx,yy=sect(header["DATASEC"])[1],sect(header["DATASEC"])[0]
        x,y=x-xx.start,y-yy.start
        use=(x>=50)&(x<=xx.stop-xx.start-50)&(y>=50)&(y<=yy.stop-yy.start-50)&(influence<=65)
        if use.sum()<24:
            continue
        indices=np.flatnonzero(use)
        reference=np.column_stack([x[use],y[use]])
        pix=image(hdu)
        x0,x1=max(10,int(x[use].min())-45),min(pix.shape[1]-10,int(x[use].max())+46)
        y0,y1=max(10,int(y[use].min())-45),min(pix.shape[0]-10,int(y[use].max())+46)
        region=pix[y0:y1,x0:x1]
        height=np.percentile(region,98)
        peaks=(region==maximum_filter(region,size=7))&(region>height)&(region<53000)
        dy,dx=np.where(peaks)
        observed=[]
        for i,j in zip(dy,dx):
            if not (3<=i<region.shape[0]-3 and 3<=j<region.shape[1]-3):
                continue
            patch=region[i-2:i+3,j-2:j+3]
            weights=np.maximum(patch-np.median(patch),0)
            if weights.sum()<=0:
                continue
            sub=np.arange(-2,3)
            observed.append([j+x0+float((weights.sum(axis=0)*sub).sum()/weights.sum()),
                             i+y0+float((weights.sum(axis=1)*sub).sum()/weights.sum())])
        observed=np.array(observed)
        tree=cKDTree(observed)
        train=reference[::2]
        diff=(observed[None,:,:]-train[:,None,:]).reshape(-1,2)
        diff=diff[np.linalg.norm(diff,axis=1)<32]
        if len(diff)==0:
            continue
        def count(shift,points,limit):
            measured,near=tree.query(points+shift,distance_upper_bound=limit)
            match=np.isfinite(measured)
            return match,near[match],measured[match]
        def score(shift):
            m,idx,error=count(shift,train,2.4)
            return (len(np.unique(idx)),-float(np.mean(error)) if len(error) else -100)
        shift=max(diff,key=score)
        for limit in (2.4,1.8):
            matched,idx,_=count(shift,train,limit)
            shift=np.median(observed[idx]-train[matched],axis=0)
        held=reference[1::2]
        match,nearest,resid=count(shift,held,1.8)
        prior,_,_=count([0,0],held,1.8)
        best=[int(i) for i in indices[1::2][match]]
        if len(resid)<8:
            continue
        target_correction=wcs.pixel_to_world(*(wcs.world_to_pixel(target)+shift))
        bary=target_correction.icrs
        east,north=target.spherical_offsets_to(SkyCoord(bary.ra.deg,bary.dec.deg,unit="deg"))
        result={"extension":n,"fitReferences":len(train),"heldOutReferences":len(held),
                "heldOutBefore":int(prior.sum()),"heldOutMatched":len(resid),"heldOutRmsPixel":float(np.sqrt(np.mean(resid**2))),
                "pixelShift":shift.tolist(),"eastNorthAtTargetArcsec":[float(east.arcsec),float(north.arcsec)],
                "heldOutIds":[int(cat[i]["Id"]) for i in best]}
        results.append(result)
        print(result,flush=True)
if not results or max(x["heldOutMatched"] for x in results)<8:
    raise ValueError("Acquisition astrometry failed")
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"acquisition":{"file":opened.name,"sha256":sha(opened)},"catalogSha256":sha(cat_path),
               "model":"translation by extension, initialized with the existing camera WCS",
               "fits":results},f,indent=2,sort_keys=True)
    f.write("\n")


