"""Reduce matched Goodman exposures and measure the NGC 1850 pair in fixed apertures."""
import csv
from hashlib import md5,sha256
import json
from itertools import combinations
from pathlib import Path
import sys
import warnings

root,work,runtime,scipy,output=map(Path,sys.argv[1:])
sys.path[:0]=[str(runtime),str(scipy)]
import numpy as np
from astropy.coordinates import SkyCoord,FK5
from astropy.io import fits
from astropy import units as u
from scipy.ndimage import gaussian_filter,maximum_filter
from scipy.spatial import cKDTree

prior=root/"BKL046-NGC1850-archivi-Australia-Gemini-20261204"
def pinned(path,pin):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pin: raise ValueError(f"Pin differs: {path.name}")
    return data

target_data=json.loads(pinned(root/"BKL046-NGC1850-WiFeS-posizione-617-corretta-20261204/riscontro-identita-e-geometria.json",
    "9dd92071958911af9ed8515b7e02c82743ae93c3f0010394238a79305299a64c"))
pair_data=json.loads(pinned(root/"BKL046-NGC1850-WiFeS-copertura-coppia-20261204/riscontro.json",
    "63d4042defdc0a6e365842e8b3b06eded35085aa5e08077ca3077648d4bcc44d"))
targets=SkyCoord([target_data["targetIcrsDegrees"],pair_data["coords"]["4661271072268077952"]["icrsGaia2016"]],unit="deg")
pin_solver="ffe1a508eff6a1ae9d59a2f40e466ec3bbddfb21e0a9633347f6e0f111ef388f"
baseline=pinned(prior/"verifica.py",pin_solver).decode()
source=baseline[baseline.index("def tangent("):baseline.index("\ndef solve(")]
source=source.replace("    peaks[:,1014:1034]=False\n","").replace("2021.01-2016.","2017.94-2016.")
source=source.replace("1023.5","(image.shape[0]-1)/2").replace("/.29","/.30").replace("<465","<350")
source=source.replace("<.31", "<.32")
exec(compile(source,str(prior/"verifica.py"),"exec"))
def triangles(points,k=8):
    close=cKDTree(points).query(points,k=k+1)[1][:,1:]
    roster={tuple(sorted((i,int(j),int(l)))) for i,neighbors in enumerate(close)
            for j,l in combinations(neighbors,2)}
    patterns=[]
    for group in sorted(roster):
        p=points[list(group)]
        sides=np.linalg.norm(p[[1,2,0]]-p[[2,0,1]],axis=1)
        order=np.argsort(sides)
        lo,mid,hi=sides[order]
        if lo<8 or hi>165 or lo+.05*hi>mid or mid+.045*hi>hi or lo+mid<1.10*hi:
            continue
        patterns.append(([lo/hi,mid/hi,hi/100],p[order]))
    return patterns

def solve(image,header,rows):
    origin=SkyCoord(header["RA"],header["DEC"],frame=FK5(equinox="J2000"),unit=(u.hourangle,u.deg)).icrs
    epoch=2017.94-2016.
    reference=SkyCoord([float(r["ra"])+epoch*float(r["pmra"] or 0)/(3600000*np.cos(np.deg2rad(float(r["dec"])))) for r in rows],
                       [float(r["dec"])+epoch*float(r["pmdec"] or 0)/3600000 for r in rows],unit="deg")
    xy=tangent(origin,reference)
    ids=np.asarray([int(r["source_id"]) for r in rows],dtype=np.int64)
    bright=np.asarray([float(r["phot_g_mean_mag"]) for r in rows])
    iso=cKDTree(xy).query(xy,k=2)[0][:,1]>1.15
    keep=(abs(xy).max(axis=1)<325)&iso&(bright<18.6)
    xy,ids=xy[keep],ids[keep]
    train=ids%3!=0
    observed=peak_catalog(image)
    tree=cKDTree(observed)
    basis=np.column_stack((xy,np.ones(len(xy))))
    center=(image.shape[0]-1)/2
    source=triangles(xy[train][:170]/.30)
    destination=triangles(observed[:215])
    lookup=cKDTree(np.asarray([p[0] for p in destination]))
    winners=[]
    probe=basis[train][:145]
    for pattern,p in source:
        for i in lookup.query_ball_point(pattern,.035):
            _,q=destination[i]
            A=np.column_stack((p*.30,np.ones(3)))
            params=np.linalg.solve(A,q)
            sv=np.linalg.svd(params[:2],compute_uv=False)
            if sv.min()<3.05 or sv.max()>3.62 or sv.max()/sv.min()>1.07 or np.max(abs(params[2]-center))>530:
                continue
            ei,ej=matched(probe@params,tree,7)
            if len(ei)>=15:
                winners.append((len(ei),params))
    if not winners: raise ValueError("No plausible Goodman triangle fit")
    guesses=[]
    for _,params in sorted(winners,key=lambda v:v[0],reverse=True)[:40]:
        for tolerance in (9,5,3.8,2.4):
            i,j=matched(basis[train]@params,tree,tolerance)
            if len(i)<12: break
            params=np.linalg.lstsq(basis[train][i],observed[j],rcond=None)[0]
        i,j=matched(basis[train]@params,tree,2.4)
        guesses.append((len(i),params))
    count,params=max(guesses,key=lambda v:v[0])
    i,j=matched(basis[~train]@params,tree,2.4)
    if count<30 or len(i)<12 or not .27<float(np.linalg.det(params[:2])**2)**(-.25)<.32:
        raise ValueError(f"Failed astrometry: training {count}, validation {len(i)}")
    p=basis[~train][i]@params
    error=np.linalg.norm(p-observed[j],axis=1)
    target_xy=tangent(origin,targets)
    target_pixels=np.column_stack((target_xy,np.ones(len(targets))))@params
    return dict(trainMatches=count,heldMatches=len(error),heldRmsPixels=float(np.sqrt(np.mean(error**2))),
                heldP95Pixels=float(np.quantile(error,.95)),targetPixels=target_pixels.tolist(),
                boresightIcrs=[float(origin.ra.deg),float(origin.dec.deg)],
                plateScaleArcsec=float(np.linalg.det(params[:2])**2)**(-.25),transform=params.tolist())
acquisition=json.loads(pinned(work/"acquisizione.json",
    "f6eec5ac69e3db41036db6c6fd3a85cc3515ee82b124c274f345d318c08f7101"))
catalog_pin="a646b6a6271e2ef9d975252a30df40d8325362def298fdf1f1934def276bdba8"
rows=list(csv.DictReader(pinned(work/"gaia-goodman.csv",catalog_pin).decode().splitlines()))
groups={}
exposures={}
calibration={}
for row in acquisition["files"]:
    file=(work if row["source"]=="new" else prior)/row["name"]
    data=pinned(file,row["sha256"])
    if md5(data,usedforsecurity=False).hexdigest()!=row["md5"]:
        raise ValueError(f"Archive MD5 mismatch: {file.name}")
    with fits.open(file) as h:
        x=h[1].header
        actual=[x[k] for k in ("CAMERA","CCDSUM","GAIN","RDNOISE","GRATING","SLIT","TRIMSEC")]
        if actual!=["Si 1110-111","2 2",1.48,3.89,"<NO GRATING>","<NO MASK>","[1:3096,1:3096]"]:
            raise ValueError(f"Readout mismatch: {file.name}")
        if x["FILTER"]!=row["filter"] or x["OBSTYPE"].lower()!=row["category"]:
            raise ValueError(f"Data type mismatch: {file.name}")
        image=h[1].data.astype(float)
        if image.shape!=(1548,1548):
            raise ValueError(f"Image shape: {file.name}")
        if row["category"]=="object":
            exposures[row["number"]]=(row["filter"],image,x.copy())
        else:
            groups.setdefault((row["category"],row["filter"]),[]).append(image)
bias_stack=np.array(groups["bias","<NO FILTER>"])
if bias_stack.shape[0]!=3: raise ValueError("Bias count")
bias=np.median(bias_stack,axis=0)
flats={}
for (kind,band),images in groups.items():
    if kind!="flat":
        continue
    if len(images)!=3: raise ValueError("Flat count")
    matrices=np.asarray(images)-bias
    factors=np.median(matrices[:,600:948,600:948],axis=(1,2))
    if (factors<10000).any() or (factors>40000).any():
        raise ValueError("Low or saturated flat")
    normalized=matrices/factors[:,None,None]
    flats[band]=np.median(normalized,axis=0)
    selection=flats[band][600:948,600:948]>.5
    deviation=np.max(np.abs(normalized[:,600:948,600:948]-flats[band][600:948,600:948]),axis=0)
    calibration[band]=dict(flatNormalizationAdu=factors.tolist(),
        flatCentralP95MaxDifference=float(np.quantile(deviation[selection],.95)))

radii=(2.0,2.5,3.0)
background_annuli=((5,8),(7,10),(9,13))
def aperture(image,raw,loc,other,rad,annulus,seconds):
    x,y=loc
    x0,y0=int(x)-14,int(y)-14
    ys,xs=np.mgrid[y0:y0+30,x0:x0+30]
    stamp=image[ys,xs]
    xp,yp=xs-x,ys-y
    distance=np.hypot(xp,yp)
    near_other=np.hypot(xs-other[0],ys-other[1])<4
    field=(distance>=annulus[0])&(distance<annulus[1])&~near_other&np.isfinite(stamp)
    A=np.column_stack((np.ones(field.sum()),xp[field],yp[field]))
    values=stamp[field]
    for _ in range(3):
        c=np.linalg.lstsq(A,values,rcond=None)[0]
        res=values-A@c
        noise=max(1.,1.4826*np.median(abs(res-np.median(res))))
        keep=abs(res)<3.5*noise
        A,values=A[keep],values[keep]
    if len(values)<28: raise ValueError("Underconstrained sky plane")
    frac=np.zeros(stamp.shape)
    for dx in np.arange(-.4,.5,.2):
        for dy in np.arange(-.4,.5,.2):
            frac+=(xp+dx)**2+(yp+dy)**2<rad**2
    frac/=25
    region=frac>0
    if not np.isfinite(stamp[region]).all() or np.max(raw[ys,xs][region])>59000:
        return None
    plane=c[0]+c[1]*xp+c[2]*yp
    flux=np.dot(frac[region],(stamp-plane)[region])
    return dict(aduPerSecond=float(flux/seconds),skyRmsAdu=float(noise),
                apertureNoiseOnlySnr=float(flux/(noise*np.sqrt(np.sum(frac[region]**2)))),
                aperturePeakAdu=float(np.max(raw[ys,xs][region])))

science=[]
for number,(band,original,header) in exposures.items():
    flat=flats[band]
    # Avoid vignetted or unstable detector regions. Background fitting excludes the paired companion.
    image=np.divide(original-bias,flat,out=np.full_like(original,np.nan),where=flat>.35)
    astrometry=solve(np.nan_to_num(image,nan=float(np.nanmedian(image))),header,rows)
    points=np.asarray(astrometry["targetPixels"])
    separation=float(np.linalg.norm(points[0]-points[1])*astrometry["plateScaleArcsec"])
    if not 3.1<separation<3.6: raise ValueError("Pair geometry changed")
    result=[]
    for rad in radii:
        for annulus in background_annuli:
            a=aperture(image,original,points[0],points[1],rad,annulus,header["EXPTIME"])
            b=aperture(image,original,points[1],points[0],rad,annulus,header["EXPTIME"])
            ratio=(a["aduPerSecond"]/b["aduPerSecond"] if a and b and min(a["aduPerSecond"],b["aduPerSecond"])>0 else None)
            result.append(dict(radiusPixels=rad,backgroundAnnulusPixels=annulus,
                               source617=a,source61=b,ratio617To61=ratio))
    science.append(dict(exposure=number,filter=band,seconds=header["EXPTIME"],
                        headerSeeingArcsec=header["SEEING"],separationArcsec=separation,
                        astrometry=astrometry,pairApertures=result))
report=dict(schema="BKL046_NGC1850_SOAR_GOODMAN_PAIR_INSTRUMENTAL_V1",acquisitionSha256=sha256((work/"acquisizione.json").read_bytes()).hexdigest(),
            gaiaSha256=catalog_pin,sourceAstrometrySha256=pin_solver,biasMedian=float(np.median(bias)),
            calibration=calibration,frames=science,
            scope="Instrumental counts; sky-RMS SNR is diagnostic and omits source Poisson noise and calibration covariance.",
            absoluteFluxCalibrated=False,independentSpectrumVerified=False,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as f:
    f.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")

