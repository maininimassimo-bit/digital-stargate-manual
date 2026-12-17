"""Fit differential smoothing of the observed STIS profile to DeMCELS projections."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy import units as u
import numpy as np


def pinned(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"{path.name}: source digest differs")
    return raw


def project(data, grid, target, angle, half_width, ring, interpolate):
    offsets=np.linspace(-3.1,3.1,125)
    other=np.linspace(-half_width,half_width,round(half_width/.05)*2+1)
    along,across=np.meshgrid(offsets,other)
    # Rotate positions in the local east/north tangent frame.
    a=angle*np.pi/180
    origin=target.skyoffset_frame()
    sky=SkyCoord((along*np.sin(a)+across*np.cos(a))*u.arcsec,
                 (along*np.cos(a)-across*np.sin(a))*u.arcsec,frame=origin)
    cx,cy=map(float,grid.world_to_pixel(target))
    iy,ix=np.mgrid[round(cy)-30:round(cy)+31,round(cx)-30:round(cx)+31]
    patch=data[iy,ix]
    view=grid.pixel_to_world(ix,iy).transform_to(origin)
    east,north=view.lon.arcsec,view.lat.arcsec
    rr=np.hypot(east,north)
    keep=(rr>=ring[0])&(rr<=ring[1])&np.isfinite(patch)
    if np.count_nonzero(keep)<50:
        raise ValueError("Insufficient planar-background support")
    matrix=np.vstack([np.ones(keep.sum()),east[keep],north[keep]]).T
    beta,_,rank,_=np.linalg.lstsq(matrix,patch[keep],rcond=None)
    if rank!=3:
        raise ValueError("Degenerate planar background")
    corrected=patch-(beta[0]+beta[1]*east+beta[2]*north)
    px,py=grid.world_to_pixel(sky)
    values=interpolate(corrected,px-ix.min(),py-iy.min())
    return offsets,np.trapezoid(values,other,axis=0)


def templates(profiles, offsets):
    blur=np.round(np.arange(0.35,1.51,.01),4)
    shifts=np.round(np.arange(-1.20,1.201,.01),4)
    bb,ss=np.meshgrid(blur,shifts,indexing="ij")
    bb,ss=bb.ravel(),ss.ravel()
    result=[]
    for row in profiles:
        w=row["windows"][0]  # The primary, widest prespecified comparison.
        pos=(np.asarray(w["detectorRows"])-w["peakRow"])*row["crossDispersionArcsecPerPixel"]
        src=np.asarray(w["countsPerDetectorRow"],dtype=float)
        grid=np.empty((len(bb),len(offsets)))
        for start in range(0,len(bb),384):
            stop=min(start+384,len(bb))
            sigma=bb[start:stop,None,None]/np.sqrt(8*np.log(2))
            delta=offsets[None,:,None]-ss[start:stop,None,None]-pos[None,None,:]
            kernel=np.exp(-0.5*(delta/sigma)**2)/sigma
            grid[start:stop]=(kernel*src[None,None,:]).sum(axis=2)
        result.append((row["file"],row["extver"],bb,ss,grid))
    return result


def selection(x,y,model):
    file,ext,blur,shift,grid=model
    centre=float(x[np.argmax(np.where(np.abs(x)<=1.0,y,-np.inf))])
    relative=np.abs(x-centre)
    core=relative<=1.4
    wings=(relative>=1.6)&(relative<=2.30)
    train=grid[:,core]
    obs=y[core]
    mean=train.mean(axis=1)
    centred=train-mean[:,None]
    amp=(centred*(obs-obs.mean())).sum(axis=1)/(centred*centred).sum(axis=1)
    off=obs.mean()-amp*mean
    residual=amp[:,None]*train+off[:,None]-obs
    objective=np.where(amp>0,(residual**2).mean(axis=1),np.inf)
    best=int(np.argmin(objective))
    scale=float(obs.max()-obs.min())
    if not np.isfinite(objective[best]) or scale<=0:
        raise ValueError("No positive profile fit")
    fit=grid[best]*amp[best]+off[best]
    return dict(stisFile=file,extver=ext,gaussianKernelFwhmArcsec=float(blur[best]),
                centroidShiftArcsec=float(shift[best]), observedPeakOffsetArcsec=centre,
                coreRmsRelativeToAmplitude=float(np.sqrt(objective[best])/scale),
                heldOutWingRmsRelativeToAmplitude=float(np.sqrt(np.mean((fit[wings]-y[wings])**2))/scale),
                heldOutWingMeanBiasRelativeToAmplitude=float(np.mean(fit[wings]-y[wings])/scale),
                optimumAtGridBoundary=bool(blur[best] in (blur.min(),blur.max()) or
                                           shift[best] in (shift.min(),shift.max())),
                fittedProfile=fit.tolist())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    base=args.archive
    d=base/"BKL046-DeMCELS-nebulose-ritagli-candidati-20261205"/"acquisizione-v2"
    h=base/"BKL046-SMP27-STIS-Halpha-profilo-trasversale-20261205"
    same_axis=base/"BKL046-SMP27-DeMCELS-asse-STIS-20261205"
    dem="e1eec7561f63d822848dcec4981b778d5232be982d8c26af74f15bb90199822c"
    ref="7f289f5578ab4d04ed855bf100eedcb8bd2ae0db8344fd9452f1f832774cf872"
    angle_pin="8987e8f34cea4cd5fa2ac65654efdd272122da5ed37ff8b647a8f18cde1608f8"
    source_pin="544f6f935f75ea7550ca40225307fee174fd4c223b1686d7c4f7feaf2d31b0ef"
    code=pinned(base/"BKL046-SMP27-DeMCELS-larghezze-core-20261205"/"verifica.py",source_pin)
    module={}
    exec(compile(code,"<directional-fit-pinned>","exec"),module)
    angle=json.loads(pinned(same_axis/"riscontro.json",angle_pin))["stisDetectorPositionAngleDeg"]
    reference=json.loads(pinned(h/"riscontro.json",ref))
    models=templates(reference["profiles"],np.linspace(-3.1,3.1,125))
    target,=[v for v in json.loads(pinned(d/"riscontro.json",dem))["targets"] if v["target"]=="SMP27"]
    ra,dec=target["hstPositionJ2000"]
    pos=SkyCoord(ra,dec,unit=("hourangle","deg"))
    rows=[]
    for tile,products in sorted(target["matchedTiles"].items()):
        row,=[p for p in products if p["kind"]=="ha_sub_r"]
        raw=pinned(d/row["file"],row["sha256"])
        if len(raw)!=row["bytes"]:
            raise ValueError("FITS size differs")
        with fits.HDUList.fromstring(raw) as image:
            hdu=image[0]
            data=np.asarray(hdu.data,dtype=np.float64)
            grid=WCS(hdu.header).celestial
            for half in (2.,3.):
                for ring in ((3.,5.),(4.,6.)):
                    x,y=project(data,grid,pos,angle,half,ring,module["bilinear"])
                    fits_test=[selection(x,y,model) for model in models]
                    rows.append(dict(tile=tile,halfProjectionWidthArcsec=half,backgroundRingArcsec=ring,
                                     positionArcsec=x.tolist(),deMcelsProfile=y.tolist(),fits=fits_test))
    report=dict(schema="BKL046_SMP27_STIS_DEMCELS_DIFFERENTIAL_SMOOTHING_V1",
                evidenceSha256=dict(demcels=dem,stis=ref,orientation=angle_pin,interpolation=source_pin),
                stisAxisEastOfNorthDeg=angle,fitCoreAbsoluteRadiusArcsec=1.4,
                heldOutWingsAbsoluteRangeArcsec=[1.6,2.30],radiusMeasuredFromObservedDeMcelsPeak=True,rows=rows,
                gaussianDifferentialApproximation=True,stisInputImageIncludesItsOwnPsf=True,
                measuresAbsoluteDeMcelsPsf=False,scientificClosuresAdded=0)
    payload=json.dumps(report,indent=2,allow_nan=False)+"\n"
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        out.write(payload)


if __name__=="__main__":
    main()
