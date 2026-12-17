import hashlib
import json
from pathlib import Path
import sys


ALIGNMENT = "aec162df9f89bf64df9e9dcc913a999721a7d48d022a98c950a5ce0932f73890"
LOADER = "2d510ad05aaa905f7d8514fcba611fbd9292cc2b8953b082870a31b20684c4ea"


def pinned(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Frozen source changed: {path.name}")
    return raw


def main():
    directory,runtime,support,archive=map(Path,sys.argv[1:])
    previous=archive/"BKL046-N11B-ACS-allineamento-visite-20261203"
    loader=previous/"verifica.py"
    source=pinned(loader,LOADER).decode()
    shift=json.loads(pinned(previous/"riscontro.json",ALIGNMENT))["shiftReferencePixels"]
    prefix,_=source.split("    def highpass(image,mask):",1)
    ns={"__file__":str(loader)}
    args=sys.argv
    try:
        sys.argv=[str(loader),str(directory),str(runtime),str(support),str(archive)]
        exec(compile(prefix+"    return locals()\n",str(loader),"exec"),ns)
        loaded=ns["main"]()
    finally:
        sys.argv=args

    np=loaded["np"]
    from scipy.ndimage import gaussian_filter,map_coordinates
    reference=loaded["reference"]
    yy,xx=np.indices((416,416),dtype=float)
    grids={"01":reference.pixel_to_world(xx,yy),
           "02":reference.pixel_to_world(xx+shift[0],yy+shift[1])}
    rows=[]
    for band in loaded["loaded"]["filters"]:
        by_order={}
        valid=np.ones(xx.shape,dtype=bool)
        for visit in grids:
            wcs,img,mask,conversion=loaded["source_images"][visit,band]
            sx,sy=wcs.world_to_pixel(grids[visit])
            for order in (0,1):
                coordinates=[sy,sx]
                coverage=map_coordinates(mask.astype(float),coordinates,order=order,
                                         mode="constant",cval=0,prefilter=False)
                values=map_coordinates(img,coordinates,order=order,mode="constant",cval=0,prefilter=False)
                by_order[visit,order]=values*conversion
                valid&=np.isclose(coverage,1.,rtol=0,atol=1e-10)
        mean=(by_order["01",1]+by_order["02",1])/2
        detail=mean-gaussian_filter(mean,2.)
        peak_limit=np.quantile(np.abs(detail[valid]),.95)
        quiet=valid&(np.abs(detail)<=peak_limit)
        differences={order:by_order["02",order]-by_order["01",order] for order in (0,1)}
        region_coords=np.indices((32,32),dtype=float)
        design=np.stack([np.ones((32,32)),*region_coords],axis=-1)
        totals={order:{axis:[] for axis in ("x","y","sum4")} for order in (0,1)}
        blocks=0
        for y in range(32,384,32):
            for x in range(32,384,32):
                slices=np.s_[y:y+32,x:x+32]
                keep=quiet[slices]
                if keep.sum()<768:
                    continue
                sums_mask=keep.reshape(8,4,8,4).transpose(0,2,1,3).all((2,3))
                if sums_mask.sum()<20:
                    continue
                blocks+=1
                for order,difference in differences.items():
                    tile=difference[slices]
                    coefficients=np.linalg.lstsq(design[keep],tile[keep],rcond=None)[0]
                    residue=tile-design@coefficients
                    variance=float(np.mean(residue[keep]**2))
                    if variance<=0:
                        raise ValueError("Degenerate block residual")
                    for axis,(first,second) in {"x":(np.s_[:,:-1],np.s_[:,1:]),
                                                "y":(np.s_[:-1,:],np.s_[1:,:])}.items():
                        pairs=keep[first]&keep[second]
                        v,w=residue[first][pairs],residue[second][pairs]
                        totals[order][axis].append(float(np.corrcoef(v,w)[0,1]))
                    summed=residue.reshape(8,4,8,4).transpose(0,2,1,3).sum((2,3))
                    totals[order]["sum4"].append(float(np.var(summed[sums_mask],ddof=1)/(16*variance)))
        if blocks<20:
            raise ValueError("Insufficient disjoint spatial blocks")
        for order,values in totals.items():
            summary={key:[float(t) for t in np.quantile(samples,[.25,.5,.75])]
                     for key,samples in values.items()}
            rows.append(dict(band=band,interpolation="nearest" if order==0 else "bilinear",
                             blocks=blocks,quartiles=summary))
    result=dict(schema="BKL046_N11B_ACS_RESAMPLING_RESIDUAL_COVARIANCE_V1",
                alignedShiftReferencePixels=shift,regionPixelSize=32,rejectedBrightDetailFraction=.05,
                rows=rows,pureDetectorNoiseIdentified=False,physicalFluxQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
