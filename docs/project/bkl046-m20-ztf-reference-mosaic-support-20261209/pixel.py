from collections import defaultdict
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

TARGET="895e8de4205e0fef17169a02d806494a770008f81b6bd631a5f482d4d627cb79"
SELECTION="78683a6e2f77d0aaacc610a7e2b42f645c07b23bfa1fddc0403c60cd0f681107"
SUFFIXES=("sciimg.fits","mskimg.fits")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def samples(sky, wcs, image, mask):
    x,y=wcs.world_to_pixel(sky)
    height,width=image.shape
    valid=np.isfinite(x)&np.isfinite(y)&(x>=0)&(y>=0)&(x<width-1)&(y<height-1)
    indices=np.flatnonzero(valid)
    xx,yy=np.floor(x[indices]).astype(int),np.floor(y[indices]).astype(int)
    ok=np.ones(len(indices),dtype=bool)
    for ox,oy in ((0,0),(0,1),(1,0),(1,1)):
        ok&=np.isfinite(image[yy+oy,xx+ox])&(mask[yy+oy,xx+ox]==0)
    return valid,np.isin(np.arange(sky.size),indices[ok])


def measure(image_path,mask_path,skies,field,ccd,q):
    with fits.open(image_path) as science,fits.open(mask_path) as quality:
        data, mask=science[0].data,quality[0].data
        header=science[0].header
        assert data.ndim==2 and data.shape==mask.shape and np.issubdtype(mask.dtype,np.integer)
        assert tuple(int(header[k]) for k in ("FIELDID","CCDID","QID"))==(field,ccd,q)
        assert header["FILTER"]=="ZTF_r" and header["INFOBITS"]==0
        wcs=WCS(header,naxis=2)
        mask_wcs=WCS(quality[0].header,naxis=2)
        h,w=data.shape
        test_x=np.array([0,(w-1)/2,w-1,w-1,0])
        test_y=np.array([0,(h-1)/2,h-1,0,h-1])
        mismatch=wcs.pixel_to_world(test_x,test_y).separation(mask_wcs.pixel_to_world(test_x,test_y)).arcsec
        assert np.isfinite(mismatch).all() and np.max(mismatch)<.001
        return {key:samples(sky,wcs,data,mask) for key,sky in skies.items()}


def main(root,target,output):
    assert digest(target)==TARGET
    header=fits.getheader(target)
    wcs=WCS(header,naxis=2)
    height,width=header["NAXIS2"],header["NAXIS1"]
    skies={}
    for margin in (0,64):
        x,y=np.meshgrid(np.linspace(-.5-margin,width-.5+margin,257),
                        np.linspace(-.5-margin,height-.5+margin,257))
        skies[str(margin)]=wcs.pixel_to_world(x.ravel(),y.ravel()).icrs
    raw=(root/"singole-riscontro.json").read_bytes()
    assert sha256(raw).hexdigest()==SELECTION
    selected=json.loads(raw)["coverage"]["64"]["allNightUnion"]["contributors"]
    data=(root/"acquisizione-singole.json").read_bytes()
    downloads={row["file"]:row for row in json.loads(data)}
    seen=set()
    report=[]
    covered=defaultdict(list)
    for row in selected:
        stamp,field,ccd,q=row["rfid"].split("/")
        stem=f"ztf_{stamp}_{int(field):06d}_zr_c{int(ccd):02d}_o_q{int(q)}"
        files=[stem+"_"+suffix for suffix in SUFFIXES]
        seen.update(files)
        if any("sha256" not in downloads[leaf] for leaf in files):
            report.append(dict(stamp=stamp,field=int(field),ccd=int(ccd),quadrant=int(q),
                               state="PRODUCT_UNAVAILABLE",available=[leaf for leaf in files if "sha256" in downloads[leaf]]))
            continue
        paths=[root/leaf for leaf in files]
        for path in paths:
            record=downloads[path.name]
            assert path.stat().st_size==record["bytes"] and digest(path)==record["sha256"]
        result=measure(*paths,skies,int(field),int(ccd),int(q))
        metrics={}
        for margin,(inside,okay) in result.items():
            covered[margin].append(okay)
            metrics[margin]=dict(pointsInside=int(inside.sum()),finiteUnflaggedFourNeighbors=int(okay.sum()))
        report.append(dict(stamp=stamp,field=int(field),ccd=int(ccd),quadrant=int(q),
                           state="SCREENED",grids=metrics))
    assert seen==downloads.keys()
    total={key:dict(reticleSamples=sky.size,validUnion=int(np.logical_or.reduce(covered[key]).sum()) if covered[key] else 0)
           for key,sky in skies.items()}
    result=dict(schema="BKL046_M20_ZTF_SINGLE_EPOCH_PIXEL_REFERENCE_V1",acquisitionSha256=sha256(data).hexdigest(),
                targetSha256=TARGET,selectedTiles=len(selected),tileChecks=report,union=total,
                physicalFullFieldWithMargin=total["64"]["reticleSamples"]==total["64"]["validUnion"],
                absoluteDiffuseBackgroundVerified=False,nativeExecutions=0,scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,allow_nan=False,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(value) for value in sys.argv[1:]))
