import csv
from hashlib import file_digest
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import astropy.units as u
import numpy as np


SMOOTHED={"119.sm.fits.gz":"eab13658077e233337c4ddb2f973a124503ec460205fc7cb49d2df7dbd01114a",
          "153.sm.fits.gz":"8441f1c58a9b5fef062a6475a2a0b4b420e44df521ca0c3a46e78d75651c019f"}


def checked(path,expected):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==expected,path.name
    return path


def shassa(path, sky, center):
    with fits.open(path,memmap=False) as h:
        hdu,=h
        assert hdu.header["BUNIT"]=="dR"
        blank=hdu.header["BLANK"]
        wcs=WCS(hdu.header,naxis=2).celestial
        height,width=hdu.shape
        data=np.asarray(hdu.data,dtype=float)
        rec={}
        for label,grid in sky.items():
            x,y=wcs.world_to_pixel(grid)
            inside=np.isfinite(x)&np.isfinite(y)&(x>=-.5)&(y>=-.5)&(x<width-.5)&(y<height-.5)
            xx=np.floor(x[inside]+.5).astype(int)
            yy=np.floor(y[inside]+.5).astype(int)
            pixel=data[yy,xx]
            ok=np.isfinite(pixel)&(pixel!=blank)
            ids=np.full(grid.size,-1,dtype=int)
            ids[np.flatnonzero(inside)[ok]]=yy[ok]*width+xx[ok]
            values=np.full(grid.size,np.nan)
            values[np.flatnonzero(inside)[ok]]=pixel[ok]/10
            rec[label]=(ids,values)
        x,y=np.meshgrid(np.arange(width),np.arange(height))
        cx,cy=wcs.world_to_pixel(center)
        near=(np.abs(x-cx)<30)&(np.abs(y-cy)<30)
        xp,yp=x[near],y[near]
        val=data[yp,xp]
        sep=center.separation(wcs.pixel_to_world(xp,yp)).arcsec
        bins={}
        for lo,hi in zip((0,120,240,360),(120,240,360,450),strict=True):
            use=(sep>=lo)&(sep<hi)&np.isfinite(val)&(val!=blank)
            bins[f"{lo}-{hi}"]=dict(nativePixels=int(use.sum()),medianRayleigh=float(np.median(val[use])/10) if use.any() else None)
        return rec,bins,hdu.header["DATE-OBS"]


def support(sample):
    ids,values=sample
    _, indexes=np.unique(ids,return_index=True)
    pixels=values[indexes]
    pixels=pixels[np.isfinite(pixels)]
    return dict(skySamples=int((ids>=0).sum()),uniqueNativePixels=len(pixels),
                medianRayleigh=float(np.median(pixels)) if len(pixels) else None)


def paired(first,second):
    a,x=first
    b,y=second
    inside=(a>=0)&(b>=0)
    pairs,index=np.unique(np.stack((a[inside],b[inside]),axis=1),axis=0,return_index=True)
    n=len(pairs)
    diffs=y[inside][index]-x[inside][index]
    return dict(skySamples=int(inside.sum()),uniqueNativePixelPairs=n,
                median153Minus119Rayleigh=float(np.median(diffs)) if n else None,
                p90AbsoluteDifferenceRayleigh=float(np.quantile(np.abs(diffs),.9)) if n else None)


def vphas(path,sky):
    cover={key:np.zeros(grid.size,dtype=bool) for key,grid in sky.items()}
    with fits.open(path) as hdus:
        for image in hdus[1:]:
            wcs=WCS(image.header,naxis=2).celestial
            h,w=image.shape
            for key,grid in sky.items():
                x,y=wcs.world_to_pixel(grid)
                cover[key]|=np.isfinite(x)&np.isfinite(y)&(x>=0)&(y>=0)&(x<w-1)&(y<h-1)
    return {key:int(values.sum()) for key,values in cover.items()}


def main(root,work,smoothed,out):
    inputs=checked(work/"acquisizione.json","e9dcae35e58b8b32807f669dc720ff3bbe2a0b320a2b7c5ce82eff6c29f8ca8e")
    manifest=json.loads(inputs.read_bytes())
    gaps=root/"BKL046-M20-DECam-Riscontro-Lacune-ZTF-20261209"/"riscontro.csv"
    with checked(gaps,"5fc789687412d2b1d3c7006e44e17570291474f827e362e50b8b0c63e175787c").open(newline="") as stream:
        points=list(csv.DictReader(stream))
    center=SkyCoord(270.675,-22.971666666666668,unit="deg")
    axis=np.linspace(-450,450,129)
    x,y=np.meshgrid(axis,axis)
    sky=dict(field=center.spherical_offsets_by(x.ravel()*u.arcsec,y.ravel()*u.arcsec),center=SkyCoord([center]))
    for flag,label in (("256","ztfSaturation"),("4096","ztfHalo")):
        selected=[(float(r["raDeg"]),float(r["decDeg"])) for r in points if r["ztfCommonDq"]==flag]
        ra,dec=zip(*selected)
        sky[label]=SkyCoord(list(ra),list(dec),unit="deg")
    files={row["file"]:(work,row["sha256"]) for row in manifest}
    files.update({name:(smoothed,pin) for name,pin in SMOOTHED.items()})
    maps={}
    slices={}
    for name,(directory,pin) in sorted(files.items()):
        rec,bins,date=shassa(checked(directory/name,pin),sky,center)
        slices[name]=rec
        maps[name]=dict(date=date,sha256=pin,support={key:support(pair) for key,pair in rec.items()},radialProfile=bins)
    reference=root/"BKL046-ZTF-M20-VPHAS-FITS-20261207"
    prior_cuts={name:vphas(checked(reference/name,pin),sky) for name,pin in {
        "ha.fits":"a8f2f0477ae6b523c1a83b1ec0981decbd4e67a52e9d3f5697b710abdfc9a3f1",
        "r.fits":"7a0378e5fda26e20bc933bfc0184a45be69801afc51d3f7a7e7af9a4f9316be3"}.items()}
    common={suffix:{key:paired(slices[f"119{suffix}"][key],slices[f"153{suffix}"][key]) for key in sky}
            for suffix in (".fl.fits.gz",".sm.fits.gz")}
    report=dict(schema="BKL046_TRIFID_SHASSA_TRUE_CENTER_REFERENCE_V1",maps=maps,crossField=common,
                priorVphasSodaCropCoverage=prior_cuts,arcsecHalfWidth=450,gridSide=129,
                continuumOrPassbandTransferQualified=False, nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
