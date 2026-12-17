"""Register direct COSMOS frames to Gaia and compare with the observed slit trace."""
import csv
from hashlib import md5,sha256
import json
from pathlib import Path
import sys

root,work,runtime,scipy,output=map(Path,sys.argv[1:])
sys.path[:0]=[str(runtime),str(scipy)]
import numpy as np
from astropy.coordinates import SkyCoord,FK5
from astropy.io import fits
from astropy import units as u
from scipy.ndimage import gaussian_filter,maximum_filter
from scipy.spatial import cKDTree

def pinned(path,pin):
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pin: raise ValueError(f"Pin differs: {path.name}")
    return data

target_data=json.loads(pinned(root/"BKL046-NGC1850-WiFeS-posizione-617-corretta-20261204/riscontro-identita-e-geometria.json",
    "9dd92071958911af9ed8515b7e02c82743ae93c3f0010394238a79305299a64c"))
pair_data=json.loads(pinned(root/"BKL046-NGC1850-WiFeS-copertura-coppia-20261204/riscontro.json",
    "63d4042defdc0a6e365842e8b3b06eded35085aa5e08077ca3077648d4bcc44d"))
targets=SkyCoord([target_data["targetIcrsDegrees"],pair_data["coords"]["4661271072268077952"]["icrsGaia2016"]],unit="deg")
pins=dict(a031="6ef93423f67d8886a75cc36612d0a83c",b093="29bc49ff5c12ceac2fc8860c6d74d076",
          c150="c513c2f4d4320780943aa0caf162e681",d225="5bff9a2278cbbe3c9d31384f15ef7ed8",
          e286="fda346d71b66c143f015e34a85ff326a",
          ha="97a9a8a143b1808e741cad173e8a8377",sii="6074daa2220c5b419de2e472aa3e8bf6",
          cont="096f2a9869c020caf9b90896254aa8de",
          **{"cosmos-55390":"01795377c942dc0b2e55734a4dff82f0","cosmos-55391":"e6dcedacc030845d2d6fd8f15e20419e",
          "cosmos-55392":"98c85dd3596ed752b69bbfb33a1e5709","cosmos-55393":"a677147ac8a1ca80022f84b629c00065",
          "cosmos-55394":"a2cbe3275c7816465f0fb12a10b45d8d",
          "arc-c149":"44e5193279f059873f1643acda710bf2","arc-d224":"1edd57dbc80d6838c5a255e61d0ae486"})
hashes={}
for name,expected in pins.items():
    raw=(work/f"{name}-original.dat").read_bytes()
    if md5(raw,usedforsecurity=False).hexdigest()!=expected:
        raise ValueError(f"NOIRLab file hash: {name}")
    hashes[name]=dict(md5=expected,sha256=sha256(raw).hexdigest(),bytes=len(raw))

def dual(name):
    with fits.open(work/f"{name}-original.dat") as f:
        if len(f)!=3:
            raise ValueError("Unexpected amplifier roster")
        images=[]
        for i,hdu in enumerate(f[1:]):
            if hdu.header["DETSEC"]!=f"[{1024*i+1}:{1024*(i+1)},1025:3072]" or hdu.data.shape!=(2048,1074):
                raise ValueError("Unexpected detector geometry")
            image=hdu.data.astype(float)
            images.append(image[:,:1024]-np.median(image[:,1024:],axis=1)[:,None])
        return np.hstack(images),f[0].header.copy()

def tangent(origin,coords):
    off=coords.transform_to(origin.skyoffset_frame())
    return np.column_stack((off.lon.arcsec,off.lat.arcsec))

def peak_catalog(image):
    passed=gaussian_filter(image,1.3)-gaussian_filter(image,8)
    peaks=(passed==maximum_filter(passed,size=9))
    peaks[:28,:]=False
    peaks[-28:,:]=False
    peaks[:,:28]=False
    peaks[:,-28:]=False
    peaks[:,1014:1034]=False
    iy,ix=np.where(peaks)
    cut=np.argsort(passed[iy,ix])[::-1][:350]
    points=[]
    for y,x in zip(iy[cut],ix[cut],strict=True):
        patch=passed[y-3:y+4,x-3:x+4]
        weight=np.maximum(patch-np.median(patch),0)
        if weight.sum()>0:
            gx,gy=np.meshgrid(np.arange(x-3,x+4),np.arange(y-3,y+4))
            points.append([(gx*weight).sum()/weight.sum(),(gy*weight).sum()/weight.sum()])
    return np.asarray(points)

def matched(values, tree, cut):
    error,index=tree.query(values,distance_upper_bound=cut)
    ids=np.flatnonzero(np.isfinite(error))
    ids=ids[np.argsort(error[ids])]
    _,unique=np.unique(index[ids],return_index=True)
    return ids[unique],index[ids[unique]]

def solve(image,header,rows):
    origin=SkyCoord(header["RA"],header["DEC"],frame=FK5(equinox="J2000"),unit=(u.hourangle,u.deg)).icrs
    epoch=2021.01-2016.
    reference=SkyCoord([float(r["ra"])+epoch*float(r["pmra"] or 0)/(3600000*np.cos(np.deg2rad(float(r["dec"])))) for r in rows],
                       [float(r["dec"])+epoch*float(r["pmdec"] or 0)/3600000 for r in rows],unit="deg")
    xy=tangent(origin,reference)
    ids=np.asarray([int(r["source_id"]) for r in rows],dtype=np.int64)
    bright=np.asarray([float(r["phot_g_mean_mag"]) for r in rows])
    iso=cKDTree(xy).query(xy,k=2)[0][:,1]>1.6
    keep=(abs(xy).max(axis=1)<465)&iso&(bright<18.5)
    xy,ids=xy[keep],ids[keep]
    train=ids%3!=0
    observed=peak_catalog(image)
    tree=cKDTree(observed)
    ref=xy[train][:140]
    pixels=observed[:155]
    candidates=[]
    box=180
    bin_size=9
    for mirror in (-1,1):
        for angle in range(0,360,2):
            a=np.deg2rad(angle)
            M=np.asarray([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])*np.asarray([[mirror],[1]])/.29
            predicted=ref@M+1023.5
            delta=(pixels[None,:,:]-predicted[:,None,:]).reshape(-1,2)
            inside=(abs(delta)<box).all(axis=1)
            ij=np.floor((delta[inside]+box)/bin_size).astype(int)
            grid=np.bincount(ij[:,0]*40+ij[:,1],minlength=1600)
            k=int(np.argmax(grid))
            candidates.append((int(grid[k]),M,np.asarray([k//40,k%40])*bin_size-box+bin_size/2))
    basis=np.column_stack((xy,np.ones(len(xy))))
    fits_out=[]
    for _,M,offset in sorted(candidates,key=lambda v:v[0],reverse=True)[:30]:
        params=np.vstack((M,1023.5+offset))
        for tolerance in (16,8,4,2.4):
            i,j=matched(basis[train]@params,tree,tolerance)
            if len(i)<9: break
            params=np.linalg.lstsq(basis[train][i],observed[j],rcond=None)[0]
        i,j=matched(basis[train]@params,tree,2.4)
        fits_out.append((len(i),params))
    count,params=max(fits_out,key=lambda v:v[0])
    i,j=matched(basis[~train]@params,tree,2.4)
    if count<30 or len(i)<12 or not .27<float(np.linalg.det(params[:2])**2)**(-.25)<.31:
        raise ValueError(f"Failed astrometry: training {count}, validation {len(i)}")
    p=basis[~train][i]@params
    error=np.linalg.norm(p-observed[j],axis=1)
    target_xy=tangent(origin,targets)
    target_pixels=np.column_stack((target_xy,np.ones(len(targets))))@params
    return dict(trainMatches=count,heldMatches=len(error),heldRmsPixels=float(np.sqrt(np.mean(error**2))),
                heldP95Pixels=float(np.quantile(error,.95)),targetPixels=target_pixels.tolist(),
                boresightIcrs=[float(origin.ra.deg),float(origin.dec.deg)],
                plateScaleArcsec=float(np.linalg.det(params[:2])**2)**(-.25),transform=params.tolist())

rows=list(csv.DictReader(pinned(work/"gaia-cosmos.csv",
    "eebecc9ebb36bde662d7edaca6a07ecd3b94ceb0d51e84b825a620f5579a72f3").decode().splitlines()))
trace_image,trace_header=dual("cosmos-55392")
profile=np.median(trace_image[100:1950,100:1950],axis=1)
slit=int(np.argmax(profile))+100
if trace_header["SLITWHL"]!="3pxB 3pxB" or not 1588<slit<1620:
    raise ValueError("Unexpected slit acquisition")
trace=np.array([np.argmax(np.median(trace_image[1490:1710,i:i+200],axis=1))+1490 for i in range(200,1800,200)])
solutions={}
for name in ("cosmos-55390","cosmos-55391"):
    image,h=dual(name)
    if abs(h["GCCROTAT"]-trace_header["GCCROTAT"])>1e-5:
        raise ValueError("Different rotator setting")
    fit=solve(image,h,rows)
    fit["targetToMedianSlitArcsec"]=[abs(pos[1]-float(np.median(trace)))*fit["plateScaleArcsec"] for pos in fit["targetPixels"]]
    solutions[name]=fit
if max(abs(np.asarray(solutions["cosmos-55390"]["targetPixels"])-np.asarray(solutions["cosmos-55391"]["targetPixels"])).ravel())>12:
    raise ValueError("Independent direct images disagree on target positions")
rc=[]
for name in ("a031","b093","c150","d225","e286"):
    h=fits.getheader(work/f"{name}-original.dat",1)
    center=SkyCoord(h["RA"],h["DEC"],unit=(u.hourangle,u.deg),frame=FK5(equinox="J2000")).icrs
    across=tangent(center,targets)[:,1]
    if float(h["POSANG"])!=90 or h["GRATING"]!="G380" or int(h["SLITWIDT"])!=150:
        raise ValueError("Unexpected RC slit or grating")
    rc.append(dict(file=name,object=h["OBJECT"],grating=h["GRATING"],crossSlitArcsec=across.tolist()))
spectra=[]
for name in ("cosmos-55393","cosmos-55394"):
    with fits.open(work/f"{name}-original.dat") as h:
        x=h[0].header
        if x["SLITWHL"]!=trace_header["SLITWHL"] or x["GCCROTAT"]!=trace_header["GCCROTAT"]:
            raise ValueError("Slit identity changed")
        base=SkyCoord(trace_header["RA"],trace_header["DEC"],unit=(u.hourangle,u.deg))
        actual=SkyCoord(x["RA"],x["DEC"],unit=(u.hourangle,u.deg))
        spectra.append(dict(file=name,headerPointingSeparationArcsec=float(base.separation(actual).arcsec),
                            grism=x["DISPERSR"],target=x["OBJECT"]))
for name in ("ha","sii","cont"):
    h=fits.getheader(work/f"{name}-original.dat",1)
    if h["GRATING"]!="<NO GRATING>" or h["SLIT"]!="<NO MASK>":
        raise ValueError("Unexpected Goodman spectroscopic component")
result=dict(schema="BKL046_NGC1850_NOIRLAB_SLIT_REGISTRATION_V1",pins=hashes,
            targetOrder=["617","61"],referenceTargetGaiaHash="9dd92071958911af9ed8515b7e02c82743ae93c3f0010394238a79305299a64c",
            actualTraceRows=trace.tolist(),medianSlitRow=float(np.median(trace)),directImages=solutions,
            spectra=spectra,rcSlits=rc,goodmanImagingOnly=True,independentSpectrumVerified=False,
            nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as file:
    file.write(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")

