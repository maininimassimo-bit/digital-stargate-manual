import csv
from hashlib import file_digest
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
import astropy.units as u
import numpy as np


def pinned(path,want):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==want,path.name
    return path


def data_grid(path,expected_product,band,sky):
    cover={key:np.zeros(grid.size,dtype=bool) for key,grid in sky.items()}
    finite={key:mask.copy() for key,mask in cover.items()}
    detectors={}
    with fits.open(path) as hdus:
        ph=hdus[0].header
        assert ph["ARCFILE"]==expected_product+".fits.fz"
        assert ph["HIERARCH ESO INS FILT1 NAME"]==band
        for image in hdus[1:]:
            assert image.name.startswith("ESO_CCD_#") and image.header["BUNIT"]=="ADU"
            wcs=WCS(image.header,naxis=2).celestial
            h,w=image.shape
            counts={}
            for key,grid in sky.items():
                x,y=wcs.world_to_pixel(grid)
                inside=np.isfinite(x)&np.isfinite(y)&(x>=0)&(y>=0)&(x<w-1)&(y<h-1)
                ix,iy=np.floor(x[inside]).astype(int),np.floor(y[inside]).astype(int)
                ok=np.logical_and.reduce([np.isfinite(image.data[iy+dy,ix+dx]) for dy,dx in ((0,0),(0,1),(1,0),(1,1))])
                cover[key]|=inside
                finite[key][np.flatnonzero(inside)[ok]]=True
                counts[key]=dict(covered=int(inside.sum()),finite=int(ok.sum()))
            detectors[image.name]=counts
        info=dict(exposureSeconds=ph["EXPTIME"],date=ph["DATE-OBS"],product=expected_product,detectors=detectors,
                  support={key:dict(covered=int(cover[key].sum()),finite=int(finite[key].sum())) for key in sky})
        return finite,info


def main(work,root,out):
    evidence=json.loads(pinned(work/"acquisizione.json","8f2e6436cb0aba64f45e28dcbc8d055d99908f6bee9da4cd0096bc6bca4eabd4").read_bytes())
    gaps=root/"BKL046-M20-DECam-Riscontro-Lacune-ZTF-20261209"/"riscontro.csv"
    with pinned(gaps,"5fc789687412d2b1d3c7006e44e17570291474f827e362e50b8b0c63e175787c").open(newline="") as stream:
        points=list(csv.DictReader(stream))
    center=SkyCoord(270.675,-22.971666666666668,unit="deg")
    axis=np.linspace(-450,450,129)
    x,y=np.meshgrid(axis,axis)
    sky=dict(field=center.spherical_offsets_by(x.ravel()*u.arcsec,y.ravel()*u.arcsec),center=SkyCoord([center]))
    for flag,label in (("256","ztfSaturation"),("4096","ztfHalo")):
        selected=[(float(r["raDeg"]),float(r["decDeg"])) for r in points if r["ztfCommonDq"]==flag]
        ra,dec=zip(*selected)
        sky[label]=SkyCoord(list(ra),list(dec),unit="deg")
    usable={}
    info={}
    for row in evidence:
        role=row["role"]
        assert role in ("ha","r") and row["file"]==f"{role}.fits"
        band="NB_659" if role=="ha" else "r_SDSS"
        path=pinned(work/row["file"],row["sha256"])
        assert path.stat().st_size==row["bytes"]
        usable[role],info[role]=data_grid(path,row["product"],band,sky)
        xml=ET.parse(work/f"{role}-datalink.xml").getroot()
        mentions=[]
        for node in xml.iter():
            if node.tag.split("}")[-1]=="TR":
                fields=[child.text for child in node]
                if "ANCILLARY.WEIGHTMAP" in fields and "#auxiliary" in fields:
                    mentions.append(dict(url=fields[1],sizeBytes=int(fields[7]),filename=fields[8]))
        assert len(mentions)==1
        info[role]["associatedConfidence"]=mentions[0]
    elapsed=float(abs((Time(info["ha"]["date"])-Time(info["r"]["date"])).to_value(u.min)))
    assert elapsed<=115
    report=dict(schema="BKL046_VPHAS_TRIFID_CENTERED_PAIRED_FITS_V1",exposureStartSeparationMinutes=elapsed,products=info,
                grids={key:dict(samples=grid.size,pairFinite=int((usable["ha"][key]&usable["r"][key]).sum()))
                       for key,grid in sky.items()},
                confidenceApplied=False,photometricReferenceQualified=False,
                scientificClosures=0,nativeExecutions=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
