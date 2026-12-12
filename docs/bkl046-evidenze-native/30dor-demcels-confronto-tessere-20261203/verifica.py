"""Compare continuum-subtracted DeMCELS mosaic values on held-out sky blocks."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

runtime, archive, hst, output = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS


def pinned(path, expected):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest() == expected
    return path


def sample(image, wcs, sky):
    x,y = wcs.world_to_pixel(sky)
    assert np.isfinite(x).all() and np.isfinite(y).all()
    ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
    assert ((ix>=0)&(iy>=0)&(ix+1<image.shape[1])&(iy+1<image.shape[0])).all()
    left,right=x-ix,1-(x-ix)
    bottom,top=y-iy,1-(y-iy)
    samples=(right*top*image[iy,ix]+left*top*image[iy,ix+1]+
             right*bottom*image[iy+1,ix]+left*bottom*image[iy+1,ix+1])
    assert np.isfinite(samples).all()
    return np.median(samples.reshape(16,8,16,8),axis=(1,3)).ravel()


assets=sorted(json.loads((archive/"ingressi.json").read_bytes())["assets"],key=lambda row:row["tile"])
base=json.loads((hst/"ingressi.json").read_bytes())[0]
assert base["root"]=="ib6wd2btq" and len(assets)==2
with fits.open(pinned(hst/base["file"],base["sha256"]),memmap=True) as hdus:
    ext=next(ext for ext in hdus if ext.name=="SCI" and ext.header["CCDCHIP"]==2)
    header=ext.header
    px=np.linspace(0.5,header["NAXIS1"]-1.5,128)
    py=np.linspace(0.5,header["NAXIS2"]-1.5,128)
    x,y=np.meshgrid(px,py)
    sky=WCS(header,hdus).celestial.pixel_to_world(x,y)

cells={}
for row in assets:
    with fits.open(pinned(archive/row["name"],row["sha256"]),memmap=True) as hdus:
        cells[row["tile"]]=sample(hdus[0].data,WCS(hdus[0].header).celestial,sky)

xx,yy=np.meshgrid(np.arange(16),np.arange(16))
x,y=xx.ravel(),yy.ravel()
splits={
    "checkerEven":(x+y)%2==0,"checkerOdd":(x+y)%2==1,
    "left":x<4,"right":x>=12,"top":y<4,"bottom":y>=12,
}
one,two=cells.values()
comparisons={}
for key,first,second in (("T09ToT08",one,two),("T08ToT09",two,one)):
    data=[]
    for name,holdout in splits.items():
        train=~holdout
        design=np.column_stack((np.ones(len(first)),first))
        shift=float(np.median(second[train]-first[train]))
        offset,scale=np.linalg.lstsq(design[train],second[train],rcond=None)[0]
        scale=float(scale)
        assert scale>0
        residuals={}
        for profile,prediction in (("raw",first),("trainOffset",first+shift),
                                   ("trainScaleAndOffset",design@np.array([offset,scale]))):
            error=second[holdout]-prediction[holdout]
            residuals[profile]=dict(signedMedianDN=float(np.median(error)),
                                    medianAbsoluteDN=float(np.median(abs(error))),
                                    p90AbsoluteDN=float(np.quantile(abs(error),.9)))
        data.append(dict(fold=name,trainBlocks=int(train.sum()),holdoutBlocks=int(holdout.sum()),
                         trainMedianOffsetDN=shift, trainAffineScale=scale,methods=residuals))
    comparisons[key]=data

with output.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(dict(schema="BKL046_30DOR_DEMCELS_TILE_OVERLAP_DIAGNOSTIC_V1",
         fieldHstMetadataId=base["root"],blocks=256,sourceSha256={row["tile"]:row["sha256"] for row in assets},
         byDirection=comparisons, hstSciencePixelsExamined=False, pixelWeightsSupplied=False,
         independentNoiseModel=False, absolutePhotometryQualified=False, nativeExecutions=0),
         stream,indent=2,sort_keys=True,allow_nan=False)
    stream.write("\n")

