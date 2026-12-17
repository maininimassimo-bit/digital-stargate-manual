from csv import DictReader
from datetime import datetime,timezone
from hashlib import file_digest,sha256
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS

TARGET="895e8de4205e0fef17169a02d806494a770008f81b6bd631a5f482d4d627cb79"
PINS={"ref":"29eba6e19116e0e17a02808cae94917699c4efe71616ad7b3ed99582e33626e9",
      "deep":"61e0302811bab1927d6804c20b8f5d0830145d81e7ef8b1ba7e8c72a264b7471"}


def vectors(ra,dec):
    points=SkyCoord(ra,dec,unit="deg").icrs
    return points.cartesian.xyz.value.T


def utc(value):
    return datetime.fromisoformat(value)


def define(row, observed):
    points=vectors([float(row[f"ra{i}"]) for i in range(1,5)],
                   [float(row[f"dec{i}"]) for i in range(1,5)])
    center=vectors(float(row["ra"]),float(row["dec"]))
    normals=np.cross(points,np.roll(points,-1,axis=0))
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    signs=normals@center
    assert np.min(np.abs(signs))>1.e-6
    normals*=np.sign(signs)[:,None]
    assert np.min(normals@points.T)>-1.e-9
    first,last=utc(row["startobsdate"]),utc(row["endobsdate"])
    assert first<=last
    return dict(rfid=row["rfid"],field=int(row["field"]),ccd=int(row["ccdid"]),quadrant=int(row["qid"]),
                nframes=int(row["nframes"]),intervalExcludesTarget=not(first<=observed<=last),
                first=first.isoformat(),last=last.isoformat()), normals


def best_cover(masks, count):
    if not masks:
        return dict(points=0, exactCover=None)
    union=np.logical_or.reduce([mask for _,mask in masks])
    if not union.all():
        return dict(points=int(union.sum()),exactCover=None)
    for size in range(1,len(masks)+1):
        for members in combinations(masks,size):
            if np.logical_or.reduce([x[1] for x in members]).all():
                return dict(points=count,exactCover=[x[0] for x in members])
    raise ValueError("Inconsistent candidate union")


def evaluate(meta, sky, shape):
    points=sky.cartesian.xyz.value.T
    result=[]
    all_masks=[]
    disjoint=[]
    for entry,normals in meta:
        mask=np.all(points@normals.T>=-1.e-13,axis=1)
        if not mask.any():
            continue
        result.append(dict(entry,points=int(mask.sum())))
        all_masks.append((entry["rfid"],mask))
        if entry["intervalExcludesTarget"]:
            disjoint.append((entry["rfid"],mask))
    return dict(reticle=list(shape),samples=points.shape[0],union=best_cover(all_masks,len(points)),
                provenTimeDisjointUnion=best_cover(disjoint,len(points)),candidates=result)


def main(root,target,output):
    with target.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==TARGET
    header=fits.getheader(target)
    assert header["FILTER"]=="ZTF_r"
    width,height=header["NAXIS1"],header["NAXIS2"]
    observed=Time(header["OBSMJD"],format="mjd",scale="utc").to_datetime(timezone=timezone.utc)
    wcs=WCS(header,naxis=2)
    result={}
    for kind,pin in PINS.items():
        raw=(root/f"{kind}.csv").read_bytes()
        assert sha256(raw).hexdigest()==pin
        rows=list(DictReader(raw.decode("ascii").splitlines()))
        assert len({row["rfid"] for row in rows})==len(rows)==10
        assert all(row["filtercode"]=="zr" and int(row["infobits"])==0 for row in rows)
        meta=[define(row,observed) for row in rows]
        metrics={}
        for margin in (0,64):
            side=257
            x,y=np.meshgrid(np.linspace(-.5-margin,width-.5+margin,side),
                            np.linspace(-.5-margin,height-.5+margin,side))
            sky=wcs.pixel_to_world(x.ravel(),y.ravel()).icrs
            metrics[str(margin)]=evaluate(meta,sky,x.shape)
        result[kind]=metrics
    report=dict(schema="BKL046_M20_ZTF_REFERENCE_FOOTPRINT_V1",targetSha256=TARGET,targetUtc=observed.isoformat(),
                targetSkyShapePx=[width,height],irsaResponsePins=PINS,referencePixelSupportVerified=False,
                absoluteDiffuseBackgroundVerified=False,nativeExecutions=0,scientificClosures=0,candidateSets=result)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
