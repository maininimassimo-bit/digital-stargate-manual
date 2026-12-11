from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import sys

import numpy as np
import astropy.units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS

PLAN="88730145888136d74efac59c90e12468c553206b274222677a1b426c43ed9e5c"
GEOMETRY="e1495216f7e8c58b22e1e56c4cdaa71eb0b812e53d201b2353c95d1874401108"
SIDE=129


def checked(path,pin):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==pin,path


def section(text):
    m=re.fullmatch(r"\[(\d+):(\d+),(\d+):(\d+)\]",text)
    if not m:
        raise ValueError(f"Unknown DATASEC format: {text}")
    a,b,c,d=map(int,m.groups())
    assert a<=b and c<=d
    return (a-1,b-1,c-1,d-1)


def within(x,y,rect):
    a,b,c,d=rect
    return (x>=a)&(x<=b)&(y>=c)&(y<=d)


def compare(sky,path):
    with fits.open(path) as hdus:
        h=hdus[0].header
        data=hdus[0].data
        both=[(section(h[f"DATASEC{amp}"]),float(h[f"SATURAT{amp}"])) for amp in "AB"]
        ds=section(h["DATASEC"])
        wcs=WCS(h,naxis=2).celestial
        x,y=wcs.world_to_pixel(sky)
        height,width=data.shape
        inside=np.isfinite(x)&np.isfinite(y)&(x>=0)&(y>=0)&(x<width-1)&(y<height-1)
        ix,iy=np.floor(x[inside]).astype(int),np.floor(y[inside]).astype(int)
        science=np.ones(len(ix),dtype=bool)
        unsaturated=science.copy()
        for dx,dy in ((0,0),(0,1),(1,0),(1,1)):
            xx,yy=ix+dx,iy+dy
            sample=data[yy,xx]
            good=within(xx,yy,ds)
            first,second=[within(xx,yy,rect) for rect,_ in both]
            assert np.array_equal(first|second,good) and not (first&second).any()
            science&=good
            unsaturated&=np.isfinite(sample)&((first&(sample<both[0][1]))|(second&(sample<both[1][1])))
        return dict(samples=sky.size,fourNeighborsDataSec=int(science.sum()),
                    fourFiniteBelowRawCeiling=int(unsaturated.sum()))


def ztf_mask(sky,path):
    with fits.open(path) as hdus:
        h=hdus[0].header
        data=hdus[0].data
        assert h["FILTER"]=="ZTF_r" and h["FIELDID"]==1324
        t=Time(h["OBSMJD"],format="mjd",scale="utc").isot
        assert t.startswith("2025-05-09")
        x,y=WCS(h,naxis=2).world_to_pixel(sky)
        height,width=data.shape
        inside=np.isfinite(x)&np.isfinite(y)&(x>=0)&(y>=0)&(x<width-1)&(y<height-1)
        ix,iy=np.floor(x[inside]).astype(int),np.floor(y[inside]).astype(int)
        flags=np.bitwise_or.reduce([data[iy+dy,ix+dx] for dy,dx in ((0,0),(0,1),(1,0),(1,1))]).astype(np.uint16)
        usable=(flags&(65535^2050))==0
        return dict(samples=sky.size,fourNeighborsInside=int(inside.sum()),maskOnlyUpperBound=int(usable.sum()))


def main(work,decam,output):
    geom=(work/"riscontro.json").read_bytes()
    assert sha256(geom).hexdigest()==GEOMETRY
    assert not json.loads(geom)["catalogPositionInside"]
    plan_file=decam/"protocollo.json"
    checked(plan_file,PLAN)
    catalog=SkyCoord(*json.loads(geom)["catalogRaDecDeg"],unit="deg").icrs
    grids={}
    for half in (60,300,450):
        x,y=np.meshgrid(np.linspace(-half,half,SIDE),np.linspace(-half,half,SIDE))
        grids[str(half)]=catalog.spherical_offsets_by(x.ravel()*u.arcsec,y.ravel()*u.arcsec)
    plan=json.loads(plan_file.read_bytes())
    views=[]
    for row in plan["inputs"]:
        if row["fullRoot"]!="new":
            continue
        path=decam/row["full"]
        checked(path,row["fullSha256"])
        views.append(dict(file=row["full"],sha256=row["fullSha256"],
                          grids={key:compare(sky,path) for key,sky in grids.items()}))
    assert len(views)==3
    manifest=(work/"acquisizione.json").read_bytes()
    products=json.loads(manifest)
    available=[row for row in products if "sha256" in row]
    assert len(available)==1 and available[0]["stamp"]=="20250509371586" and "mskimg" in available[0]["product"]
    ref=available[0]
    path=work/ref["file"]
    checked(path,ref["sha256"])
    reports={key:ztf_mask(sky,path) for key,sky in grids.items()}
    center=ztf_mask(SkyCoord([catalog]),path)
    assert center["fourNeighborsInside"]==1
    result=dict(schema="BKL046_TRIFID_CATALOG_CENTER_RAW_SUPPORT_V1",catalogCenterDeg=list(json.loads(geom)["catalogRaDecDeg"]),
                currentNativeOrientationFieldChanged=False,decamRawOnly=True,decamViews=views,
                durationOrFilterConversionQualified=False,ztfMask=dict(sha256=ref["sha256"],center=center,grids=reports),
                ztfSciencePairedInThisCheck=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
