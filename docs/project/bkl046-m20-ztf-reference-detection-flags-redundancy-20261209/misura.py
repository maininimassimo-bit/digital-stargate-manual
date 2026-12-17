from csv import DictReader
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

TARGET="895e8de4205e0fef17169a02d806494a770008f81b6bd631a5f482d4d627cb79"
MASK="b76c51a21eda528f1c47202f677a39e3e73da266bed15dff2e534d21cb213e56"
SCIENCE="21bfadcff35e6ee20ddff8b1276866b63beb4f813a9884afda41ddf002b1c252"
SELECTION="78683a6e2f77d0aaacc610a7e2b42f645c07b23bfa1fddc0403c60cd0f681107"
CSV="69a55b4728906c4d7ab3ab4fdc9c5b4086f31e892372c9ba6977a45f262d1bf3"
CHECKER="cdbba554dc8bba429a5314aa43c82d855dc976b5669908e82c64cc1dd8792d1a"
PRIOR="395391b8a76499303038390688c7d91d60bc105e14e3a269a88450418e3ce699"
MAIN="20250720253229/282/8/1"
SOURCE_BITS=(1<<1)|(1<<11)
DOCUMENTED_BAD_BITS=6141
POLICIES={"strictZero":65535,"instrumentalFlagsAndUnknown":65535^SOURCE_BITS,
          "ipac6141":DOCUMENTED_BAD_BITS}


def checked(path, expected):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==expected


def load(root,target):
    prior=json.loads((root/"limite-riscontro.json").read_bytes())
    for name,pin in (("limite-riscontro.json",PRIOR),("verifica.py",CHECKER),("singole-riscontro.json",SELECTION),
                     ("sci.csv",CSV)):
        checked(root/name,pin)
    adapter=runpy.run_path(str(root/"verifica.py"))
    header=fits.getheader(target)
    observed=adapter["Time"](header["OBSMJD"],format="mjd",scale="utc").to_datetime(timezone=adapter["timezone"].utc)
    selected=[item["rfid"] for item in json.loads((root/"singole-riscontro.json").read_bytes())["coverage"]["64"]["allNightUnion"]["contributors"]]
    all_tiles=[]
    with (root/"sci.csv").open("r",encoding="ascii",newline="") as stream:
        for row in DictReader(stream):
            key=f'{row["filefracday"]}/{row["field"]}/{row["ccdid"]}/{row["qid"]}'
            row=dict(row,rfid=key,startobsdate=row["obsdate"],endobsdate=row["obsdate"],nframes="1")
            meta,normals=adapter["define"](row,observed)
            assert meta["intervalExcludesTarget"]
            all_tiles.append((dict(meta,ra=float(row["ra"]),dec=float(row["dec"])),normals))
    assert len({meta["rfid"] for meta,_ in all_tiles})==456
    return prior,header,set(selected),all_tiles


def rank(sky,holes,rows,selected):
    sample=sky.cartesian.xyz.value.T[holes]
    results=[]
    for meta,normals in rows:
        key=meta["rfid"]
        if key in selected:
            continue
        new=int(np.count_nonzero(np.all(sample@normals.T>=-1.e-13,axis=1)))
        if new:
            results.append(dict(meta,geometricPotentialGain=new,night=key[:8]))
    results.sort(key=lambda row:(-row["geometricPotentialGain"],row["rfid"]))
    selected_nights=set()
    best=[]
    for row in results:
        if row["night"] in selected_nights:
            continue
        selected_nights.add(row["night"])
        best.append(row)
        if len(best)==6:
            break
    return best


def main(root,target,data,mask,output):
    for path,pin in ((target,TARGET),(data,SCIENCE),(mask,MASK)):
        checked(path,pin)
    prior,header,selected,rows=load(root,target)
    width,height=header["NAXIS1"],header["NAXIS2"]
    wcs=WCS(header,naxis=2)
    result={}
    with fits.open(mask) as dq_file,fits.open(data) as science:
        dq=dq_file[0].data
        image=science[0].data
        dq_header=dq_file[0].header
        assert np.issubdtype(dq.dtype,np.integer) and image.shape==dq.shape
        assert int(dq_header["BIT01"])==1 and "SEXTRACTOR" in dq_header.comments["BIT01"]
        assert int(dq_header["BIT11"])==11 and "PSF-EXTRACTED" in dq_header.comments["BIT11"]
        dq_wcs=WCS(dq_header,naxis=2)
        ny,nx=dq.shape
        for margin in (0,64):
            side=257
            x,y=np.meshgrid(np.linspace(-.5-margin,width-.5+margin,side),
                            np.linspace(-.5-margin,height-.5+margin,side))
            sky=wcs.pixel_to_world(x.ravel(),y.ravel()).icrs
            xyz=sky.cartesian.xyz.value.T
            others=np.logical_or.reduce([np.all(xyz@normal.T>=-1.e-13,axis=1)
                                         for meta,normal in rows if meta["rfid"] in selected-{MAIN}])
            xx,yy=dq_wcs.world_to_pixel(sky)
            inside=np.isfinite(xx)&np.isfinite(yy)&(xx>=0)&(yy>=0)&(xx<nx-1)&(yy<ny-1)
            i,j=np.floor(xx[inside]).astype(int),np.floor(yy[inside]).astype(int)
            flags=np.bitwise_or.reduce([dq[j+dy,i+dx] for dy,dx in ((0,0),(0,1),(1,0),(1,1))]).astype(np.uint16)
            finite=np.all([np.isfinite(image[j+dy,i+dx]) for dy,dx in ((0,0),(0,1),(1,0),(1,1))],axis=0)
            measures={}
            holes_by_policy={}
            for name,bits in POLICIES.items():
                usable=np.zeros(sky.size,dtype=bool)
                usable[inside]=finite & ((flags&bits)==0)
                upper=others|usable
                measures[name]=dict(primaryMeasured=int(usable.sum()),optimisticFourTileUnion=int(upper.sum()),
                                    holes=int((~upper).sum()))
                holes_by_policy[name]=~upper
            assert measures["strictZero"]["optimisticFourTileUnion"]==prior["grids"][str(margin)]["upperBoundWithMainMask"]
            assert measures["instrumentalFlagsAndUnknown"]["optimisticFourTileUnion"]<=measures["ipac6141"]["optimisticFourTileUnion"]
            result[str(margin)]=dict(samples=sky.size,policies=measures,
                                    candidateAdditionalNights=rank(sky,holes_by_policy["instrumentalFlagsAndUnknown"],rows,selected))
    report=dict(schema="BKL046_M20_ZTF_DQ_DETECTION_SEPARATION_V1",targetSha256=TARGET,scienceSha256=SCIENCE,
                maskSha256=MASK,previousStrictReportSha256=PRIOR,documentedDetectionBits=[1,11],
                otherSelectedTilesStillAssumedGeometryOnly=True,grids=result,
                absoluteDiffuseBackgroundVerified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
