"""Challenge the nominal four-arcsecond PSF on held VPHAS+ and ZTF stars."""
import ast
from collections import Counter
import csv
from hashlib import file_digest,sha256
from io import BytesIO,StringIO
import json
from math import erf,sqrt
from pathlib import Path
import sys

ROOT=Path("O:/")
PINS={
    "BKL046-M8-VPHAS-PSF-20261207/riscontro.json":"286fe72c99906157432356596921598391f680d8b93e819aff70b26b9ec2f3af",
    "BKL046-M8-Pesi-Pixel-20261207/ingressi.json":"33fe0c6306ddfc94faf564d6f8db33697b8a75ea3a8580b5f9d9bc6194073389",
    "BKL046-M8-ZTF-Gaia-Copertura-20261207/risultato.json":"fcce656354ea804e7a5f731f0827cf74f358b0b6440f45465ed5e4959f1b72dd",
    "BKL046-M8-ZTF-Gaia-Copertura-20261207/gaia.csv":"c64fd3d3552d63fc43790b55756e857a6318aea737f44211fb59c84ff5d1bd93",
    "BKL046-ZTF-Flat-Substitution-20261207/misura.py":"596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca",
    "BKL046-ZTF-M20-PS1-PSF-20261207/misura.py":"3b8631cbc9c986ec55d6db4dcd4bb630a5f3c335f459ace806d43da28c7ccce6",
}
sys.path.insert(0,str(ROOT/"BKL046-ACS-WFC-runtime-7.2.0"))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy import units
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales

FWHM_FACTOR=2.3548200450309493
TARGET=4/FWHM_FACTOR
RADII=(1.,2.,3.,5.)
BANDS={"ha":"NB_659","r":"r_SDSS","i":"i_SDSS"}


def need(condition,reason):
    if not condition:
        raise ValueError(reason)


def pinned(name):
    raw=(ROOT/name).read_bytes()
    need(sha256(raw).hexdigest()==PINS[name],"PIN:"+name)
    return raw


def functions(name, selected):
    scope=dict(np=np,proj_plane_pixel_scales=proj_plane_pixel_scales,need=need)
    tree=ast.parse(pinned(name))
    items=[x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name in selected]
    need(len(items)==len(selected),"FUNCTIONS")
    exec(compile(ast.Module(body=items,type_ignores=[]),name,"exec"),scope)
    return [scope[x] for x in selected]


def sky_at(rows,jd):
    dt=(jd-2457388.5)/365.25
    center=SkyCoord([float(r["ra"]) for r in rows],[float(r["dec"]) for r in rows],unit="deg")
    return center.spherical_offsets_by(
        np.array([float(r["pmra"]) for r in rows])*dt/3600000*units.deg,
        np.array([float(r["pmdec"]) for r in rows])*dt/3600000*units.deg)


def profile(image,quality,center,scale,native_sigma):
    if not 0<native_sigma<TARGET:
        return None,"NATIVE_TOO_WIDE"
    ksig=np.sqrt(TARGET**2-native_sigma**2)/scale
    half=int(np.ceil(7.5/scale))+int(np.ceil(4*ksig))+4
    x,y=center
    if not np.isfinite([x,y]).all():
        return None,"NO_COORDINATE"
    ix,iy=round(x),round(y)
    if ix-half<0 or iy-half<0 or ix+half>=image.shape[1] or iy+half>=image.shape[0]:
        return None,"EDGE"
    cut=(slice(iy-half,iy+half+1),slice(ix-half,ix+half+1))
    stamp=np.asarray(image[cut],dtype=float)
    good=np.isfinite(stamp)&quality(cut)
    off=np.arange(-half,half+1)
    gx,gy=np.meshgrid(off,off)
    radius=np.hypot((gx+ix-x)*scale,(gy+iy-y)*scale)
    ann=(radius>=5.5)&(radius<=7.5)
    if (ann&good).sum()<.8*ann.sum():
        return None,"BACKGROUND_MASK"
    background=np.median(stamp[ann&good])
    noise=1.4826*np.median(np.abs(stamp[ann&good]-background))
    centered=stamp-background
    core=(radius<=2)&good
    if core.sum()<.8*np.count_nonzero(radius<=2):
        return None,"CENTROID_MASK"
    w=centered[core].clip(min=0)
    if w.sum()<=30*max(noise,1e-8)*np.sqrt(core.sum()):
        return None,"LOW_SIGNAL"
    cx=float(w@gx[core]/w.sum())
    cy=float(w@gy[core]/w.sum())
    if np.hypot(cx+ix-x,cy+iy-y)*scale>1.5:
        return None,"CENTROID_OFFSET"
    ax=gx-cx
    ay=gy-cy
    support=np.arange(-int(np.ceil(4*ksig)),int(np.ceil(4*ksig))+1)
    kernel=np.exp(-.5*(support/ksig)**2)
    kernel/=kernel.sum()

    def convolve(data):
        for axis in (0,1):
            data=np.apply_along_axis(lambda line:np.convolve(line,kernel,mode="same"),axis,data)
        return data

    mass=convolve(good.astype(float))
    smooth=convolve(np.where(good,centered,0.))/np.maximum(mass,1e-15)
    around=(np.hypot(ax,ay)*scale)<=5+scale*.72
    if np.any(mass[around]<.95):
        return None,"KERNEL_MASK"
    smooth=smooth[around]
    xx=ax[around]
    yy=ay[around]
    sub=(np.arange(7)+.5)/7-.5
    radii2=((xx[:,None,None]+sub[None,:,None])*scale)**2+((yy[:,None,None]+sub[None,None,:])*scale)**2

    def gaussian_bins(grid):
        f=scale/(sqrt(2)*TARGET)
        return .5*np.array([erf((v+.5)*f)-erf((v-.5)*f) for v in grid])

    expected=gaussian_bins(xx)*gaussian_bins(yy)
    lens=[np.mean(radii2<=r*r,axis=(1,2)) for r in RADII]
    actual=np.array([smooth@weights for weights in lens])
    model=np.array([expected@weights for weights in lens])
    if actual[-1]<=0 or actual[-1]<=30*max(noise,1e-8):
        return None,"OUTER_SIGNAL"
    return (actual[:-1]/actual[-1], model[:-1]/model[-1]),None


def fold(rows,image,valid,wcs,native_sigma):
    coordinates,scale=rows
    values=[]
    ideals=[]
    reasons=Counter()
    for coordinate in coordinates:
        measured,reason=profile(image,valid,coordinate,scale,native_sigma)
        if reason is None:
            v,i=measured
            values.append(v)
            ideals.append(i)
        else:
            reasons[reason]+=1
    result=dict(heldCandidates=len(coordinates), acceptedStars=len(values), rejections=dict(reasons),
                trainingNativeSigmaArcsec=native_sigma)
    if len(values)<8:
        return dict(result,status="INSUFFICIENT_HELD_STARS")
    delta=np.asarray(values)-np.asarray(ideals)
    median=np.median(delta,axis=0)
    p90=np.percentile(np.abs(delta),90,axis=0)
    return dict(result,status="WITHIN_TOLERANCE" if np.max(np.abs(median))<=.03 and np.max(p90)<=.08 else "RESIDUAL_EXCEEDS_TOLERANCE",
                medianBias=median.tolist(), p90AbsoluteError=p90.tolist())


def vphas(root, catalog):
    prior=json.loads(pinned("BKL046-M8-VPHAS-PSF-20261207/riscontro.json"))
    manifest=json.loads(pinned("BKL046-M8-Pesi-Pixel-20261207/ingressi.json"))
    for name,pin in manifest.items():
        path=root/name
        with path.open("rb") as stream:
            need(path.stat().st_size==pin["bytes"] and file_digest(stream,"sha256").hexdigest()==pin["sha256"],
                 "VPHAS_INPUT:"+name)
    output={}
    for b in BANDS:
        output[b]={}
        with fits.open(root/f"{b}-sci.fz") as science, fits.open(root/f"{b}-conf.fz") as confidence:
            need(science[0].header["FILTER"]==BANDS[b],"VPHAS_FILTER")
            jd=Time(science[0].header["DATE-OBS"]).jd
            for key,ccd in prior["ccds"].items():
                ids=ccd["acceptedGaiaSourceIds"]
                sources=[catalog[i] for i in ids]
                sky=sky_at(sources,jd)
                ext=science[key]
                quality=confidence[key]
                wcs=WCS(ext.header).celestial
                scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs))))*3600
                need(abs(scale-ccd["nativeArcsecPerPixel"][b])<1e-10,"VPHAS_SCALE")
                locations=np.column_stack(wcs.world_to_pixel(sky))
                image=ext.data
                mask=quality.data
                mid=len(ids)//2
                output[b][key]={}
                for train in ccd["folds"]:
                    label=train["fold"]
                    test=locations[mid:] if label=="trainSouth" else locations[:mid]
                    sigma=train["byBandTrainingSigmaPixels"][b]*scale
                    output[b][key][label]=fold((test,scale),image,lambda cut:mask[cut]>=90,wcs,sigma)
                del image,mask
                del ext.data
                del quality.data
    return output


def ztf(root,catalog):
    prior=json.loads(pinned("BKL046-M8-ZTF-Gaia-Copertura-20261207/risultato.json"))
    shape, _=functions("BKL046-ZTF-M20-PS1-PSF-20261207/misura.py",("shape","aperture_fraction"))
    align,=functions("BKL046-ZTF-Flat-Substitution-20261207/misura.py",("offset_from_wcs",))
    rows=sorted((r for r in catalog.values() if 11.5<=float(r["phot_g_mean_mag"])<17.25 and r["pmra"] and r["pmdec"]),
                key=lambda r:(float(r["dec"]),int(r["source_id"])))
    coords=sky_at(rows,2457388.5)
    keep=[i for i,sky in enumerate(coords) if sky.separation(SkyCoord(270.9041666667,-24.3866666667,unit="deg")).deg<.32]
    all_anchors=SkyCoord([float(r["ra"]) for r in catalog.values()],[float(r["dec"]) for r in catalog.values()],unit="deg")
    chosen=[rows[i] for i in keep if np.count_nonzero(coords[i].separation(all_anchors).arcsec<10)==1]
    result={}
    for row in prior["pairs"]:
        ref=row["reference"]
        data={kind:(root/f"{ref}-{kind}.fits").read_bytes() for kind in ("sciimg","mskimg")}
        need(all(sha256(v).hexdigest()==row["sha256"][k] for k,v in data.items()),"VISIT_BYTES")
        with fits.open(BytesIO(data["sciimg"])) as science, fits.open(BytesIO(data["mskimg"])) as mask:
            image,h=science[0].data,science[0].header
            quality,m=mask[0].data,mask[0].header
            if all(a<=b for a,b in zip(quality.shape,image.shape,strict=True)):
                x,y,_=align(h,m,quality.shape,WCS,np)
                dq=np.full(image.shape,65535,dtype=np.uint16)
                dq[y:y+quality.shape[0],x:x+quality.shape[1]]=quality
            else:
                x,y,_=align(m,h,image.shape,WCS,np)
                dq=quality[y:y+image.shape[0],x:x+image.shape[1]]
            valid=(dq.astype(np.uint16)&(65535^2050))==0
            wcs=WCS(h).celestial
            scale=float(np.sqrt(np.prod(proj_plane_pixel_scales(wcs))))*3600
            sky=sky_at(chosen,float(h["OBSJD"]))
            anchors=np.column_stack(wcs.world_to_pixel(sky))
            accepted=[]
            for q,uv in zip(sky,anchors,strict=True):
                value,reason=shape(image,wcs,q,lambda u,v:valid[v,u])
                if reason is None:
                    accepted.append((uv,value["momentGaussianEquivalentFwhmArcsec"]/FWHM_FACTOR))
            need(len(accepted)>=40,"ZTF_TRAINING_SUPPORT")
            midpoint=len(accepted)//2
            result[ref]={}
            for label,train,test in (("trainSouth",accepted[:midpoint],accepted[midpoint:]),
                                    ("trainNorth",accepted[midpoint:],accepted[:midpoint])):
                sigma=float(np.median([value for _,value in train]))
                result[ref][label]=fold(([point for point,_ in test],scale),image,lambda cut:valid[cut],wcs,sigma)
    return result


def main(vphas_root,ztf_root,output):
    name="BKL046-M8-ZTF-Gaia-Copertura-20261207/gaia.csv"
    gaia={r["source_id"]:r for r in csv.DictReader(StringIO(pinned(name).decode("ascii")))}
    visual=vphas(vphas_root,gaia)
    transient=ztf(ztf_root,gaia)
    result=dict(schema="BKL046_M8_HELD_NOMINAL_4ARCSEC_PSF_V1",
                pins=PINS, targetFwhmArcsec=4., apertureRadiiArcsec=RADII,
                tolerance=dict(medianAbsoluteBias=.03,p90AbsoluteError=.08,minimumHeldStars=8),
                referencePixelIntegratedCircularGaussian=True,
                visual=visual, transient=transient, nativeExecutions=0, scientificClosures=0)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))
