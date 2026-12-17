from hashlib import sha256
import io
import json
from pathlib import Path
import sys


def checked(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Frozen input differs: {path.name}")
    return raw


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    dqroot=archive/"BKL046-N11B-ACS-PSF-DQ-20261203"
    status=json.loads(checked(dqroot/"sintesi.json","a7f598379cd608da651efad8b7eea803b17747e5e3fe7577c14d866b33c183f0"))
    context=json.loads(checked(dqroot/"riscontro-contesto.json","b4e798c07241ad9d6b98908e89528e87f1cb8a894d88d3d985f6cbd2f6ec6e52"))
    image_root=archive/"BKL046-N11B-HST-copertura-continuo-20261203"
    cutouts=json.loads(checked(image_root/"ritagli.json","11da0b95904ab8157920d4a87afb9749bcb9fe051aaa031daE583a88ec1494b2".lower()))
    cuts={(entry["dataset"],entry["extension"]):entry for entry in cutouts}
    context_map={(row["mosaic"],row["sourceId"]):row for row in context["rows"]}
    assert len(context_map)==len(status["slots"])==24
    radii=np.array([1.,2.,3.,4.,5.])
    yy,xx=np.mgrid[-11:12,-11:12]
    corners=np.stack([xx.ravel(),yy.ravel()],axis=-1)

    def integrate(signal,cx,cy,subdivision):
        axis=(np.arange(subdivision)+.5)/subdivision-.5
        oy,ox=np.meshgrid(axis,axis)
        offsets=np.stack([ox.ravel(),oy.ravel()],axis=-1)
        pos=corners[:,None,:]+offsets[None,:,:]-[cx,cy]
        distance=np.sum(pos**2,axis=2)
        weights=np.stack([(distance<=radius*radius).mean(axis=1) for radius in radii])
        return np.sum(weights*signal.ravel(),axis=-1)

    def profile(image,weight,px,py):
        radius=np.hypot(xx-px,yy-py)
        if not (np.isfinite(image).all() and (weight[radius<=10]>0).all()):
            raise ValueError("Invalid sample inside the profile stamp")
        outer=(radius>=6)&(radius<=10)
        plane_basis=np.stack([np.ones_like(xx),xx,yy],axis=-1)
        annular=image[outer]
        design=plane_basis[outer]
        coefficients=np.linalg.lstsq(design,annular,rcond=None)[0]
        errors=annular-design@coefficients
        mad=1.4826*np.median(np.abs(errors-np.median(errors)))
        good=np.abs(errors-np.median(errors))<=3*mad if mad>0 else np.ones(len(errors),dtype=bool)
        if good.sum()<30:
            raise ValueError("Insufficient background pixels")
        plane=plane_basis@np.linalg.lstsq(design[good],annular[good],rcond=None)[0]
        result={}
        for label,background in (("constant",np.median(annular)),("plane",plane)):
            light=image-background
            inner=np.where(radius<=2.75,np.maximum(light,0),0)
            if inner.sum()<=0:
                raise ValueError("No positive core")
            cx=float(np.sum(inner*xx)/inner.sum())
            cy=float(np.sum(inner*yy)/inner.sum())
            distance=float(np.hypot(cx-px,cy-py))
            if distance>1.7:
                raise ValueError("Profile center differs from the astrometric position")
            levels=integrate(light,cx,cy,32)
            approximation=integrate(light,cx,cy,16)
            if min(levels[-1],approximation[-1])<=0:
                raise ValueError("Flux in reference aperture is nonpositive")
            fractions=levels/levels[-1]
            numerical_error=float(np.max(np.abs(fractions-approximation/approximation[-1])))
            if not np.isfinite(fractions).all() or numerical_error>.02:
                raise ValueError("Subpixel integration did not converge")
            result[label]=dict(fractionWithin5PixelReference=fractions.tolist(),centerShiftPixels=distance,
                               apertureFlux=float(levels[-1]),subpixelDifferenceMax=numerical_error)
        return result

    synthetic=32*np.exp(-.5*((xx-.25)**2+(yy+.25)**2)/.85**2)
    first=profile(synthetic+10,np.ones_like(synthetic),.25,-.25)
    second=profile(synthetic+10+xx*.1-yy*.2,np.ones_like(synthetic),.25,-.25)
    np.testing.assert_allclose(first["plane"]["fractionWithin5PixelReference"],
                               second["plane"]["fractionWithin5PixelReference"],atol=2e-6,rtol=0)

    frames={}
    rows=[]
    for slot in status["slots"]:
        source,mosaic=slot["sourceId"],slot["mosaic"]
        if slot["containsAnyObservedSaturationRadius7"]:
            rows.append(dict(sourceId=source,mosaic=mosaic,excluded="DETECTOR_DQ_SATURATION_WITHIN7_PIXELS"))
            continue
        if slot["centralPeaksConfirmed"]==0 or any(not item["detectorChipMatches"]
                                                   for item in slot["contributions"] if item["central"]):
            raise ValueError("Detector anchor needed")
        dataset=Path(mosaic).stem
        if mosaic not in frames:
            science,weight=(cuts[dataset,name] for name in ("SCI","WHT"))
            raw=checked(image_root/science["name"],science["sha256"])
            data=fits.getdata(io.BytesIO(raw))
            cut_wcs=WCS(fits.getheader(io.BytesIO(raw))).celestial
            wht=fits.getdata(io.BytesIO(checked(image_root/weight["name"],weight["sha256"])))
            large_wcs=WCS(fits.getheader(image_root/mosaic,"SCI")).celestial
            frames[mosaic]=(data,wht,cut_wcs,large_wcs)
        data,wht,cut_wcs,large_wcs=frames[mosaic]
        original=context_map[mosaic,source]["centerPixel"]
        px,py=map(float,cut_wcs.world_to_pixel(large_wcs.pixel_to_world(*original)))
        x,y=round(px),round(py)
        if not (11<=x<data.shape[1]-11 and 11<=y<data.shape[0]-11):
            raise ValueError("Source stamp crosses cutout boundary")
        region=(slice(y-11,y+12),slice(x-11,x+12))
        diagnostic=profile(data[region].astype(float),wht[region],px-x,py-y)
        rows.append(dict(sourceId=source,mosaic=mosaic,visit=dataset.split("_")[2],
                         filter=dataset.split("_")[-1],profile=diagnostic))

    pairs=[]
    for source in sorted({row["sourceId"] for row in rows}):
        for band in ("f550m","f658n","f660n","f814w"):
            both={row["visit"]:row for row in rows if row["sourceId"]==source and row.get("filter")==band}
            if len(both)!=2:
                continue
            vectors={mode:(np.asarray(both["02"]["profile"][mode]["fractionWithin5PixelReference"])-
                           both["01"]["profile"][mode]["fractionWithin5PixelReference"]).tolist()
                     for mode in ("constant","plane")}
            pairs.append(dict(sourceId=source,filter=band,visit02Minus01=vectors))
    result=dict(schema="BKL046_N11B_ACS_DQ_SCREENED_RADIAL_PROFILES_V1",radiiPixels=radii.tolist(),
                rows=rows,pairs=pairs,profileCount=sum("profile" in row for row in rows),
                saturatedExcluded=sum("excluded" in row for row in rows),
                syntheticBackgroundInvariant=True,empiricalPsfQualified=False,nativeExecutions=0)
    with (directory/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()