"""Transfer N11B ACS aperture variances across held-out spatial quadrants."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates


ROOT=Path(__file__).resolve().parent
PROTOCOL_SHA="83e868cb30f34d7f003cbbe235db6cff60931d7ee421a6e3b0d446b7936b6641"
SOURCE_SHA="5bfb3d72703a24cca6360a7745baea1629a64f0a398e2ca29342f88a5c6d46c0"
BASELINE_SHA="d0b3d25d281d3179157a156f51d310c3e987324b53bef21ca3d03cd2def9e7f8"
ALIGNMENT_SHA="aec162df9f89bf64df9e9dcc913a999721a7d48d022a98c950a5ce0932f73890"
CUTOUT_INDEX_SHA="11da0b95904ab8157920d4a87afb9749bcb9fe051aaa031dae583a88ec1494b2"
FILTERS=("F550M","F658N","F660N","F814W")
RADII=(2,4)
PIXEL_Y,PIXEL_X=np.indices((32,32))
DESIGN=np.stack([np.ones((32,32)),PIXEL_Y,PIXEL_X],axis=-1)


def fixed(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Fixed file changed: {path.name}")
    return raw


def previous(archive,cutout_root):
    root=archive/"BKL046-N11B-ACS-covarianza-ricampionamento-20261203"
    fixed(root/"verifica.py",SOURCE_SHA)
    shift=json.loads(fixed(archive/"BKL046-N11B-ACS-allineamento-visite-20261203/riscontro.json",
                           ALIGNMENT_SHA))["shiftReferencePixels"]
    index_root=archive/"BKL046-N11B-HST-copertura-continuo-20261203"
    index=json.loads(fixed(index_root/"ritagli.json",CUTOUT_INDEX_SHA))
    by_id={(row["dataset"],row["extension"]):row for row in index}
    if len(index)!=16 or len(by_id)!=16:
        raise ValueError("Unexpected ACS cutout index")
    images={}
    for band in FILTERS:
        for visit in ("01","02"):
            dataset=f"hst_9419_{visit}_acs_wfc_{band.lower()}"
            decoded={}
            for kind in ("SCI","WHT"):
                item=by_id[dataset,kind]
                raw=fixed(cutout_root/item["name"],item["sha256"])
                with fits.open(BytesIO(raw),memmap=False) as stack:
                    if len(raw)!=item["bytes"] or len(stack)!=1 or stack[0].shape!=(416,416):
                        raise ValueError("Unexpected ACS cutout")
                    decoded[kind]=(stack[0].header.copy(),stack[0].data.astype(float))
            header,pixels=decoded["SCI"]
            wcs=WCS(header).celestial
            area=float(np.prod(proj_plane_pixel_scales(wcs)*3600))
            images[visit,band]=(wcs,pixels,decoded["WHT"][1]>0,float(header["PHOTFLAM"])/area)
    yy,xx=np.indices((416,416),dtype=float)
    reference=images["01","F550M"][0]
    grids={"01":reference.pixel_to_world(xx,yy),"02":reference.pixel_to_world(xx+shift[0],yy+shift[1])}
    grid={"images":images,"grids":grids}
    return grid,json.loads(fixed(root/"riscontro.json",BASELINE_SHA))


def residuals(data,band):
    images,grids=data["images"],data["grids"]
    planes={}
    valid=np.ones((416,416),dtype=bool)
    for visit,world in grids.items():
        wcs,image,mask,conversion=images[visit,band]
        x,y=wcs.world_to_pixel(world)
        for order in (0,1):
            coordinates=[y,x]
            cover=map_coordinates(mask.astype(float),coordinates,order=order,
                                  mode="constant",cval=0,prefilter=False)
            planes[visit,order]=conversion*map_coordinates(image,coordinates,order=order,
                                                             mode="constant",cval=0,prefilter=False)
            valid &= np.isclose(cover,1,rtol=0,atol=1e-10)
    mean=(planes["01",1]+planes["02",1])/2
    detail=mean-gaussian_filter(mean,2.)
    quiet=valid&(np.abs(detail)<=np.quantile(np.abs(detail[valid]),.95))
    return {order:planes["02",order]-planes["01",order] for order in (0,1)},quiet


def circle_masks():
    return [{radius:(PIXEL_Y-y)**2+(PIXEL_X-x)**2<=radius**2 for radius in RADII}
            for y in (5,15,25) for x in (5,15,25)]


def block_ratios(difference,quiet):
    boxes,circles=[],[]
    masks=circle_masks()
    for y in range(32,384,32):
        for x in range(32,384,32):
            region=np.s_[y:y+32,x:x+32]
            valid=quiet[region]
            if valid.sum()<768:
                continue
            box_mask=valid.reshape(8,4,8,4).transpose(0,2,1,3).all((2,3))
            if box_mask.sum()<20:
                continue
            source=difference[region]
            coefficients,_,rank,_=np.linalg.lstsq(DESIGN[valid],source[valid],rcond=None)
            fitted=source-DESIGN@coefficients
            variance=float(np.mean(fitted[valid]**2))
            if rank!=3 or variance<=0:
                raise ValueError("Invalid spatial detrend")
            summed=fitted.reshape(8,4,8,4).transpose(0,2,1,3).sum((2,3))
            square=float(np.var(summed[box_mask],ddof=1)/(16*variance))
            boxes.append(square)
            available=[item for item in masks if valid[item[4]].all()]
            if len(available)<4:
                continue
            row={"quadrant":2*int(y+16>=208)+int(x+16>=208),"centers":len(available),"square4":square}
            for radius in RADII:
                sums=[fitted[item[radius]].sum() for item in available]
                row[f"circle{radius}"]=float(np.var(sums,ddof=1)/(masks[0][radius].sum()*variance))
            if any(not np.isfinite(row[label]) or row[label]<=0 for label in ("square4","circle2","circle4")):
                raise ValueError("Degenerate aperture residual")
            circles.append(row)
    return boxes,circles


def transfer(rows,radius):
    key=f"circle{radius}"
    outcomes=[]
    for quadrant in range(4):
        held=[row[key] for row in rows if row["quadrant"]==quadrant]
        train=[row for row in rows if row["quadrant"]!=quadrant]
        if len(held)<4 or len(train)<12:
            outcomes.append({"heldQuadrant":quadrant,"heldBlocks":len(held),"trainingBlocks":len(train),
                             "status":"insufficient-spatial-blocks"})
            continue
        known=np.asarray(held)
        models={"unit":1., "square4":float(np.median([row["square4"] for row in train])),
                "matchedCircle":float(np.median([row[key] for row in train]))}
        scores={name:float(np.median(np.abs(np.log(value/known)/2))) for name,value in models.items()}
        outcomes.append({"heldQuadrant":quadrant,"heldBlocks":len(held),"trainingBlocks":len(train),
                         "status":"measured",
                         "heldMedianVarianceRatio":float(np.median(known)),
                         "predictedVarianceRatio":models,"absoluteLogRmsErrorMedian":scores})
    return outcomes


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","cutouts","output"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    fixed(ROOT/"PROTOCOLLO.md",PROTOCOL_SHA)
    data,baseline=previous(args.archive,args.cutouts)
    results=[]
    for band in FILTERS:
        difference,quiet=residuals(data,band)
        for order,method in enumerate(("nearest","bilinear")):
            expected=next(row for row in baseline["rows"] if row["band"]==band and row["interpolation"]==method)
            boxes,rows=block_ratios(difference[order],quiet)
            if len(boxes)!=expected["blocks"] or not np.allclose(np.quantile(boxes,[.25,.5,.75]),
                                                                 expected["quartiles"]["sum4"],rtol=1e-10,atol=1e-12):
                raise ValueError("Frozen 4x4 box result not reproduced")
            results.append({"band":band,"interpolation":method,"squareBaselineBlocks":len(boxes),
                "commonCircleBlocks":len(rows),"blocks":rows,
                "holdouts":{str(radius):transfer(rows,radius) for radius in RADII}})
    report={"schema":"BKL046_N11B_ACS_APERTURE_COVARIANCE_TRANSFER_V1","protocolSha256":PROTOCOL_SHA,
            "baselineSha256":BASELINE_SHA,"rows":results,"nativeExecutions":0,"scientificClosure":False}
    encoded=json.dumps(report,indent=2,sort_keys=True,allow_nan=False)
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        out.write(encoded+"\n")


if __name__=="__main__":
    main()
