"""Inject Gaussian point sources at the same sky positions in a frozen M20 sample."""
import csv
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys
import warnings

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
warnings.filterwarnings("ignore", category=FITSFixedWarning)

root, depth, metadata, ps1 = map(Path,sys.argv[1:])
pins = {
  "depth":"21407fcfa50cfdcb884e33fdde53fc14d6f6261600c6490c51461be83dea1781",
  "metadata":"146d2f31c18730edfb97d3a70c139b6edaaa9704339ba9229c16e88ce9fc6fc1",
  "ps1":"607fd6fda178c9ff7ded33fac9d0d8a23079d6ea43f064964971dd9e19952c53",
}
def pinned(path, expected):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"{path.name}: wrong bytes")
    return raw

def csv_rows(path,key):
    return list(csv.DictReader(StringIO(pinned(path,pins[key]).decode("utf-8-sig"))))

meta={row["filefracday"]:row for row in csv_rows(metadata,"metadata")}
bright_reference=np.array([(float(r["raMean"]),float(r["decMean"])) for r in csv_rows(ps1,"ps1")
                           if r["rMeanPSFMag"] and 10<float(r["rMeanPSFMag"])<19.5])
pairs=json.loads(pinned(depth,pins["depth"]))["pairs"]
acquisitions={}
for name in ("acquisizione.json","recupero.json","recupero-finale.json"):
    path=root/name
    if not path.exists():
        continue
    raw=path.read_bytes()
    pins[name]=sha256(raw).hexdigest()
    for entry in json.loads(raw.decode("utf-8-sig")):
        key=entry["ref"],entry["kind"]
        if key in acquisitions and not acquisitions[key].get("unavailable"):
            raise ValueError("Duplicate valid acquisition")
        acquisitions[key]=entry

# Pixel estimator and injection share a unit-integral Gaussian model. FWHM is
# measured separately on each image by the public ZTF pipeline.
extent=4
axis=np.arange(-extent,extent+1)
offsets=(np.arange(4)+.5)/4-.5
magnitude_grid=np.arange(18.5,21.01,.25)
center_ra, center_dec=269.86,-24.78
cosdec=np.cos(np.deg2rad(center_dec))
sky_offsets=np.array([(x,y) for y in range(-252,253,12) for x in range(-252,253,12)])
sky=np.column_stack((center_ra+sky_offsets[:,0]/(3600*cosdec),
                     center_dec+sky_offsets[:,1]/3600))
quiet=np.array([not np.any(((bright_reference[:,0]-ra)*cosdec*3600)**2+
                         ((bright_reference[:,1]-dec)*3600)**2 < 8**2) for ra,dec in sky])

def image_for(ref,kind):
    entry=acquisitions[ref,kind]
    raw=pinned(root/entry["file"],entry["sha256"])
    if raw[:2] == bytes((31,139)):
        raw=gzip.decompress(raw)
    with fits.open(BytesIO(raw)) as hdus:
        hdus.verify("exception")
        data=hdus[0].data.copy()
        hdr=hdus[0].header
        if abs(hdr["OBSJD"]-float(meta[ref]["obsjd"]))>2e-7 or hdr["FIELDID"]!=282:
            raise ValueError(f"{ref} {kind}: timestamp or field mismatch")
        if data.ndim!=2 or not (580<=min(data.shape)<=max(data.shape)<=610):
            raise ValueError(f"{ref} {kind}: incorrect footprint")
    return data,hdr,WCS(hdr).celestial

def stamps(visit):
    ref=visit["ref"]
    image,hdr,wcs=image_for(ref,"sciimg")
    mask,_,mask_wcs=image_for(ref,"mskimg")
    if (hdr["CCDID"],hdr["QID"])!=(8,1) or abs(hdr["MAGZP"]-visit["zpMag"]) > 1e-5:
        raise ValueError(f"{ref}: calibration mismatch")
    xf,yf=wcs.world_to_pixel_values(sky[:,0],sky[:,1])
    mx,my=mask_wcs.world_to_pixel_values(sky[:,0],sky[:,1])
    if max(np.max(abs((xf-mx)-np.rint(xf-mx))),np.max(abs((yf-my)-np.rint(yf-my)))) > .02:
        raise ValueError(f"{ref}: mask pixel grid differs")
    sigma=visit["fwhmPix"]/2.354820045
    valid=np.zeros(len(sky),dtype=bool)
    blank=np.zeros(len(sky))
    templates={}
    for i in np.flatnonzero(quiet):
        x,y=np.rint([xf[i],yf[i]]).astype(int)
        u,v=np.rint([mx[i],my[i]]).astype(int)
        xx,yy=axis+x,axis+y
        mm,nn=axis+u,axis+v
        if min(xx[0],yy[0],mm[0],nn[0])<0 or max(xx[-1]-image.shape[1],yy[-1]-image.shape[0],
                                                    mm[-1]-mask.shape[1],nn[-1]-mask.shape[0])>=0:
            continue
        if np.any(mask[np.ix_(nn,mm)] != 0):
            continue
        stamp=image[np.ix_(yy,xx)].astype(float)
        if not np.all(np.isfinite(stamp)):
            continue
        def integral(delta):
            return np.exp(-.5*((axis[:,None]-delta+offsets)/sigma)**2).mean(axis=1)
        psf=np.outer(integral(yf[i]-y),integral(xf[i]-x))
        psf/=psf.sum()
        centered=psf-psf.mean()
        weights=centered/np.sum(centered**2)
        blank[i]=np.sum(weights*stamp)
        valid[i]=True
        templates[i]=(stamp,psf,weights)
    return blank,valid,templates

result=[]
for pair in pairs:
    rec={"bright":pair["bright"]["ref"],"dark":pair["dark"]["ref"]}
    result.append(rec)
    needed=[(rec[s],k) for s in ("bright","dark") for k in ("sciimg","mskimg")]
    missing=[key for key in needed if acquisitions.get(key,{"unavailable":True}).get("unavailable")]
    if missing:
        rec["missing"]=missing
        continue
    inputs=[stamps(pair[s]) for s in ("bright","dark")]
    indices=np.flatnonzero(inputs[0][1]&inputs[1][1])
    if len(indices)<70:
        raise ValueError("Insufficient common blank positions")
    rec["commonPositions"]=len(indices)
    rec["cases"]={}
    for side,(blank,valid,templates) in zip(("bright","dark"),inputs):
        null=blank[indices]
        med=np.median(null)
        scale=1.4826*np.median(abs(null-med))
        if not scale>0:
            raise ValueError("Degenerate blank distribution")
        rows=[]
        for mag in magnitude_grid:
            flux=10**((pair[side]["zpMag"]-mag)/2.5)
            recovered=np.array([np.sum(w*(stamp+flux*psf)) for stamp,psf,w in (templates[i] for i in indices)])
            if np.max(abs(recovered-null-flux))>1e-8:
                raise ValueError("Injected flux conservation failed")
            rows.append(dict(magnitude=mag,fluxDn=flux,
                             recoveredSNR5=int(np.count_nonzero(recovered-med>=5*scale))))
        rec["cases"][side]=dict(blankMedianDn=med,madScaleDn=scale,blankFalseAbove5=int(np.count_nonzero(null-med>=5*scale)),
                                 magnitudes=rows)
print(json.dumps(dict(schema="BKL046_ZTF_M20_TARGETED_INJECTION_2019_V1",pins=pins,
                      minCommonPositions=70,plannedPositions=len(sky),quietReferencePositions=int(quiet.sum()),
                      magnitudes=magnitude_grid.tolist(),pairs=result,sourcePhotonNoiseAdded=False,
                      nativeExecutions=0,scientificClosures=0),sort_keys=True,indent=2))

