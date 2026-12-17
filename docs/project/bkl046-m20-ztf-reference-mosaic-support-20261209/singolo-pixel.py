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
HELPER="19175e3b453d689d36cde8882020abb630c7a212d372bd180ed60e26e014cc43"


def main(measure,target,data,mask,output):
    assert sha256(measure.read_bytes()).hexdigest()==HELPER
    adapter=runpy.run_path(str(measure))
    for path,pin in ((target,TARGET),(data,SCIENCE),(mask,MASK)):
        with path.open("rb") as stream:
            assert file_digest(stream,"sha256").hexdigest()==pin
    header=fits.getheader(target)
    recovered=fits.getheader(data)
    assert abs(recovered["OBSMJD"]-60876.2532292)<1e-8
    wcs=WCS(header,naxis=2)
    height,width=header["NAXIS2"],header["NAXIS1"]
    skies={}
    for margin in (0,64):
        x,y=np.meshgrid(np.linspace(-.5-margin,width-.5+margin,257),
                        np.linspace(-.5-margin,height-.5+margin,257))
        skies[str(margin)]=wcs.pixel_to_world(x.ravel(),y.ravel()).icrs
    samples=adapter["measure"](data,mask,skies,282,8,1)
    report={key:dict(inside=int(inside.sum()),finiteUnflaggedFourNeighbors=int(flags.sum()),samples=flags.size)
            for key,(inside,flags) in samples.items()}
    result=dict(schema="BKL046_M20_ZTF_SINGLE_EPOCH_SCIENCE_MASK_SUPPORT_V1",targetSha256=TARGET,
                scienceSha256=SCIENCE,maskSha256=MASK,grid=report,mosaicQualified=False,
                absoluteDiffuseBackgroundVerified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
