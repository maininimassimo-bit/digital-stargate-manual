from csv import DictReader
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

TARGET="895e8de4205e0fef17169a02d806494a770008f81b6bd631a5f482d4d627cb79"
MASK="b76c51a21eda528f1c47202f677a39e3e73da266bed15dff2e534d21cb213e56"
SELECTION="78683a6e2f77d0aaacc610a7e2b42f645c07b23bfa1fddc0403c60cd0f681107"
CSV="69a55b4728906c4d7ab3ab4fdc9c5b4086f31e892372c9ba6977a45f262d1bf3"
CHECKER="cdbba554dc8bba429a5314aa43c82d855dc976b5669908e82c64cc1dd8792d1a"
MAIN="20250720253229/282/8/1"


def main(root,target,mask_file,output):
    checker=root/"verifica.py"
    assert sha256(checker.read_bytes()).hexdigest()==CHECKER
    adapter=runpy.run_path(str(checker))
    with target.open("rb") as stream:
        assert adapter["file_digest"](stream,"sha256").hexdigest()==TARGET
    with mask_file.open("rb") as stream:
        assert adapter["file_digest"](stream,"sha256").hexdigest()==MASK
    raw=(root/"singole-riscontro.json").read_bytes()
    assert sha256(raw).hexdigest()==SELECTION
    selected=[row["rfid"] for row in json.loads(raw)["coverage"]["64"]["allNightUnion"]["contributors"]]
    assert len(set(selected))==4 and MAIN in selected
    raw=(root/"sci.csv").read_bytes()
    assert sha256(raw).hexdigest()==CSV
    header=fits.getheader(target)
    target_wcs=WCS(header,naxis=2)
    height,width=header["NAXIS2"],header["NAXIS1"]
    observed=adapter["Time"](header["OBSMJD"],format="mjd",scale="utc").to_datetime(timezone=adapter["timezone"].utc)
    entries={}
    for row in DictReader(raw.decode("ascii").splitlines()):
        key=f'{row["filefracday"]}/{row["field"]}/{row["ccdid"]}/{row["qid"]}'
        if key not in selected:
            continue
        row=dict(row,rfid=key,startobsdate=row["obsdate"],endobsdate=row["obsdate"],nframes="1")
        entries[key]=adapter["define"](row,observed)[1]
    assert entries.keys()==set(selected)
    result={}
    with fits.open(mask_file) as hdus:
        dq=hdus[0].data
        dq_wcs=WCS(hdus[0].header,naxis=2)
        ny,nx=dq.shape
        for margin in (0,64):
            xx,yy=np.meshgrid(np.linspace(-.5-margin,width-.5+margin,257),
                              np.linspace(-.5-margin,height-.5+margin,257))
            sky=target_wcs.pixel_to_world(xx.ravel(),yy.ravel()).icrs
            xyz=sky.cartesian.xyz.value.T
            others=np.logical_or.reduce([np.all(xyz@normal.T>=-1.e-13,axis=1)
                                         for key,normal in entries.items() if key!=MAIN])
            x,y=dq_wcs.world_to_pixel(sky)
            inside=np.isfinite(x)&np.isfinite(y)&(x>=0)&(y>=0)&(x<nx-1)&(y<ny-1)
            i,j=np.floor(x[inside]).astype(int),np.floor(y[inside]).astype(int)
            clean=np.zeros(len(x),dtype=bool)
            clean[inside]=np.all([dq[j+dy,i+dx]==0 for dy,dx in ((0,0),(0,1),(1,0),(1,1))],axis=0)
            geometric=others|np.all(xyz@entries[MAIN].T>=-1.e-13,axis=1)
            potential=others|clean
            result[str(margin)]=dict(samples=sky.size,metadataOnlyUnion=int(geometric.sum()),
                                     upperBoundWithMainMask=int(potential.sum()),
                                     maximumSupportFraction=float(potential.mean()),
                                     centerPointsLostWithMask=int(np.count_nonzero(geometric&~potential)))
    report=dict(schema="BKL046_M20_ZTF_FOUR_EPOCH_TILE_DQ_UPPER_BOUND_V1",targetSha256=TARGET,maskSha256=MASK,
                grids=result,otherTileMasksApplied=False,exactSciencePixelsVerified=False,
                absoluteDiffuseBackgroundVerified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
