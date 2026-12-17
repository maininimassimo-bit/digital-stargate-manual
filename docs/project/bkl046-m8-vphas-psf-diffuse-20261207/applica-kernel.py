"""Apply the held stellar VPHAS+ kernels to frozen M8 diffuse sample centers."""
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import sys

ROOT=Path("O:/")
PINS={
    "BKL046-M8-VPHAS-PSF-20261207/riscontro.json":"286fe72c99906157432356596921598391f680d8b93e819aff70b26b9ec2f3af",
    "BKL046-M8-Pesi-Pixel-20261207/ingressi.json":"33fe0c6306ddfc94faf564d6f8db33697b8a75ea3a8580b5f9d9bc6194073389",
    "BKL046-M8-Pesi-Pixel-20261207/campioni.npz":"4af0e7d20184abe7222348433f625e755804aef00008a137f0c374546a609e90",
}
sys.path.insert(0,str(ROOT/"BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS

BANDS={"ha":"NB_659","r":"r_SDSS","i":"i_SDSS"}


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(name):
    raw=(ROOT/name).read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],"PIN:"+name)
    return raw


def derive_kernels(ccds):
    kernels={}
    for name,row in ccds.items():
        if row["status"]!="MEASURED":
            continue
        need({fold["fold"] for fold in row["folds"]}=={"trainSouth","trainNorth"},"FOLD_ROSTER")
        scale=row["nativeArcsecPerPixel"]
        widths={b:float(np.mean([f["byBandTrainingSigmaPixels"][b] for f in row["folds"]]))*scale[b]
                for b in BANDS}
        target=max(widths.values())
        sigmas={b:np.sqrt(max(0.,target**2-width**2))/scale[b] for b,width in widths.items()}
        kernels[name]=dict(sigmaNativePixels=sigmas, targetSigmaArcsec=target, inputSigmaArcsec=widths,
                           commonMaskRadius=int(np.ceil(4*max(sigmas.values()))))
    return kernels


def blend(data,mask,x,y,radius,sigma):
    n=len(x)
    available=np.ones(n,dtype=bool)
    for dx in range(-radius,radius+1):
        for dy in range(-radius,radius+1):
            available &= np.isfinite(data[y+dy,x+dx]) & (mask[y+dy,x+dx]>=90)
    result=np.full(n,np.nan)
    u,v=x[available],y[available]
    if sigma<=1e-10:
        result[available]=data[v,u]
        return result
    support=np.arange(-int(np.ceil(4*sigma)),int(np.ceil(4*sigma))+1)
    weights=np.exp(-.5*(support/sigma)**2)
    weights/=weights.sum()
    blended=np.zeros(len(u),dtype=float)
    for dx,a in zip(support,weights,strict=True):
        for dy,b in zip(support,weights,strict=True):
            blended+=a*b*data[v+dy,u+dx]
    result[available]=blended
    return result


def map_band(sky,baseline,raw_dir,key,band,kernels):
    flux=np.full(sky.shape,np.nan)
    covered=np.zeros(sky.shape,dtype=bool)
    checks={}
    with fits.open(raw_dir/f"{key}-sci.fz") as science, fits.open(raw_dir/f"{key}-conf.fz") as confidence:
        need(science[0].header["FILTER"]==band,"FILTER")
        for name,model in kernels.items():
            ext=science[name]
            conf=confidence[name]
            need(ext.shape==conf.shape,"SHAPE")
            height,width=ext.shape
            x,y=WCS(ext.header).celestial.world_to_pixel(sky)
            finite=np.isfinite(x)&np.isfinite(y)
            u,v=(np.rint(np.where(finite,t,0)).astype(int) for t in (x,y))
            inside=finite&(u>=0)&(u<width)&(v>=0)&(v<height)
            need(not (covered&inside).any(),"AMBIGUOUS_CCD")
            chip=int(name.split("#")[1])
            need(np.array_equal(inside,baseline[key+"_chips"]==chip),"CHIP_REPLAY")
            covered|=inside
            if inside.any():
                radius=model["commonMaskRadius"]
                margin=inside&(u>=radius)&(v>=radius)&(u<width-radius)&(v<height-radius)
                xs=u[inside]
                ys=v[inside]
                need(radius>0 and margin.any(),"KERNEL_DOMAIN")
                left=max(0,int(xs.min())-radius)
                right=min(width,int(xs.max())+radius+1)
                top=max(0,int(ys.min())-radius)
                bottom=min(height,int(ys.max())+radius+1)
                data=ext.section[top:bottom,left:right]
                mask=conf.section[top:bottom,left:right]
                native=data[ys-top,xs-left]
                weight=mask[ys-top,xs-left]
                need(np.array_equal(native,baseline[key+"_flux"][inside],equal_nan=True)
                     and np.array_equal(weight,baseline[key+"_quality"][inside]),"NATIVE_PIXEL_REPLAY")
                flux[margin]=blend(data,mask,u[margin]-left,v[margin]-top,radius,model["sigmaNativePixels"][key])
                checks[name]=dict(nativeCenters=int(inside.sum()), matchedCenters=int(np.isfinite(flux[margin]).sum()))
    return flux,checks


def main(raw_dir,output,table):
    stars=json.loads(pinned("BKL046-M8-VPHAS-PSF-20261207/riscontro.json"))
    need(stars["heldFolds"]==12 and not stars["diffuseTransferQualified"],"PSF_SCOPE")
    kernels=derive_kernels(stars["ccds"])
    need(len(kernels)==6,"CCD_KERNELS")
    manifest=json.loads(pinned("BKL046-M8-Pesi-Pixel-20261207/ingressi.json"))
    for name,pin in manifest.items():
        path=raw_dir/name
        with path.open("rb") as stream:
            need(path.stat().st_size==pin["bytes"] and file_digest(stream,"sha256").hexdigest()==pin["sha256"],
                 "VPHAS_BYTES:"+name)
    with np.load(BytesIO(pinned("BKL046-M8-Pesi-Pixel-20261207/campioni.npz"))) as original:
        sky=SkyCoord(original["ra"],original["dec"],unit="deg")
        matched,by_band={},{}
        for key,band in BANDS.items():
            matched[key],by_band[key]=map_band(sky,original,raw_dir,key,band,kernels)
        condition=np.logical_and.reduce([np.isfinite(matched[key]) for key in BANDS])
        native=np.logical_and.reduce([np.isfinite(original[key+"_flux"])&(original[key+"_quality"]>=90) for key in BANDS])
        need(np.all(native[condition]),"COMMON_SUPPORT_NOT_SUBSET")
    with table.open("xb") as stream:
        np.savez_compressed(stream,ha=matched["ha"],r=matched["r"],i=matched["i"],common=condition)
    report=dict(schema="BKL046_M8_VPHAS_PSF_KERNEL_TRANSFER_V1",pins=PINS,kernels=kernels,byBand=by_band,
                nativeThreeBandQuality90=int(native.sum()), commonThreeBandKernelSupport=int(condition.sum()),
                matchedSampleTableSha256=sha256(table.read_bytes()).hexdigest(),
                targetIsPerCcdBroadestTrainingBand=True, absoluteFourArcsecResponseQualified=False,
                scientificClosures=0,nativeExecutions=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
