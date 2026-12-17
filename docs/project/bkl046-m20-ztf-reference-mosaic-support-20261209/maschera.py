from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

TARGET="895e8de4205e0fef17169a02d806494a770008f81b6bd631a5f482d4d627cb79"
MASK="b76c51a21eda528f1c47202f677a39e3e73da266bed15dff2e534d21cb213e56"


def checked(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=expected:
            raise ValueError(f"{path.name}: pin differs")


def main(target, mask_file, output):
    checked(target,TARGET)
    checked(mask_file,MASK)
    target_header=fits.getheader(target)
    target_wcs=WCS(target_header,naxis=2)
    width,height=target_header["NAXIS1"],target_header["NAXIS2"]
    report={}
    with fits.open(mask_file) as hdus:
        mask=hdus[0].data
        header=hdus[0].header
        assert header["FIELDID"]==282 and abs(header["OBSMJD"]-60876.2532292)<1e-8 and header["FILTER"]=="ZTF_r"
        assert mask.ndim==2 and np.issubdtype(mask.dtype,np.integer)
        mask_wcs=WCS(header,naxis=2)
        ny,nx=mask.shape
        for margin in (0,64):
            xx,yy=np.meshgrid(np.linspace(-.5-margin,width-.5+margin,257),
                              np.linspace(-.5-margin,height-.5+margin,257))
            sky=target_wcs.pixel_to_world(xx.ravel(),yy.ravel())
            x,y=mask_wcs.world_to_pixel(sky)
            inside=np.isfinite(x)&np.isfinite(y)&(x>=0)&(y>=0)&(x<nx-1)&(y<ny-1)
            i,j=np.floor(x[inside]).astype(int),np.floor(y[inside]).astype(int)
            flags=np.bitwise_or.reduce([mask[j+dy,i+dx] for dx,dy in ((0,0),(0,1),(1,0),(1,1))])
            by_flag={str(int(k)):int(v) for k,v in zip(*np.unique(flags,return_counts=True),strict=True)}
            report[str(margin)]=dict(samples=sky.size,fourNeighborsInside=int(inside.sum()),
                                     fourNeighborsUnflagged=int((flags==0).sum()),orFlags=by_flag)
    result=dict(schema="BKL046_M20_ZTF_REFERENCE_DQ_SUPPORT_UPPER_BOUND_V1",targetSha256=TARGET,maskSha256=MASK,
                grids=report,sciencePixelsVerified=False,mosaicQualified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
