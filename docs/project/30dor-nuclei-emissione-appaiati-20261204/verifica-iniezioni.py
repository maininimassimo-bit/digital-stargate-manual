"""Look for paired compact line-emission responses on native grids."""
from hashlib import sha256
from pathlib import Path
import json
import sys
import warnings

out, archive, runtime, support=map(Path,sys.argv[1:])
sys.path[:0]=[str(runtime),str(support)]
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
from astropy import units as u
from scipy.ndimage import gaussian_filter,maximum_filter
from scipy.optimize import least_squares

series=archive/"BKL046-30Dor-MUSE-ritagli-replica-20261203"
decam=archive/"BKL046-30Dor-DeMCELS-candidato-fondo-20261203"
catalogue=archive/"BKL046-30Dor-PSF-stelle-comuni-20261203"/"riscontro.json"
a_pin="a515b5849f63efe30c099d5742453e6d931dcd6e0c16628b11c80bf98efd9e1a"
d_pin="fb04e426019110df544880096925a03164d139aaf2628c90126389aa6838059b"
g_pin="245f7231f9cc66ae215161946178a7abe8d4cdec6280dd1c8ed9e49fe5cf9055"
bands=((6554.,6560.),(6563.,6574.),(6575.,6581.))
focus=SkyCoord(84.64284925734249*u.deg,-69.10196717518609*u.deg)


def pin(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Different pinned image or metadata: {path.name}")
    return raw


def local(name,wcs,data):
    pix=proj_plane_pixel_scales(wcs)*3600
    scale=float(np.sqrt(np.prod(pix)))
    if not .11<scale<.32 or max(pix)/min(pix)>1.02:
        raise ValueError(f"Unexpected image grid: {name}, {pix}")
    return name,wcs,np.asarray(data,dtype=float),scale


def muse_map(row):
    p=series/row["leaf"]
    raw=pin(p,row["sha256"])
    if len(raw)!=row["bytes"]:
        raise ValueError("Unexpected cube length")
    with fits.open(p,memmap=True) as f:
        h=f["DATA"].header
        stats=f["STAT"].data
        data=f["DATA"].data
        if h["CUNIT3"].casefold() not in ("angstrom","ang") or h["CTYPE3"]!="AWAV":
            raise ValueError(f"Unexpected spectral scale: {h['CUNIT3']}, {h['CTYPE3']}")
        step=h.get("CD3_3",h.get("CDELT3"))
        wave=h["CRVAL3"]+(np.arange(data.shape[0])+1-h["CRPIX3"])*step
        select=[(wave>=lo)&(wave<hi) for lo,hi in bands]
        if min(int(k.sum()) for k in select)<3:
            raise ValueError("Incomplete fixed spectral windows")
        measured=np.logical_or.reduce(select)
        good=np.isfinite(data[measured]).all(axis=0)&np.isfinite(stats[measured]).all(axis=0)&(stats[measured]>0).all(axis=0)
        blue,line,red=select
        blue_level=np.median(data[blue],axis=0)
        red_level=np.median(data[red],axis=0)
        t=(wave[line].mean()-wave[blue].mean())/(wave[red].mean()-wave[blue].mean())
        continuum=blue_level*(1-t)+red_level*t
        integrated=np.where(good,(data[line].sum(axis=0)-line.sum()*continuum)*abs(step),np.nan)
        return local(row["label"],WCS(h).celestial,integrated)


catalogue_rows=json.loads(pin(catalogue,g_pin))["candidates"]
gaia=SkyCoord([k["ra"] for k in catalogue_rows]*u.deg,[k["dec"] for k in catalogue_rows]*u.deg)
muse_rows={r["label"]:r for r in json.loads(pin(series/"acquisizione.json",a_pin))}
maps={k:muse_map(muse_rows[k]) for k in ("A818","A785","C003","C037")}
for row in json.loads(pin(decam/"ingressi.json",d_pin))["assets"]:
    p=decam/row["name"]
    if len(pin(p,row["sha256"]))!=row["bytes"]:
        raise ValueError("Unexpected DeMCELS length")
    with fits.open(p,memmap=True) as f:
        maps[row["tile"]]=local(row["tile"],WCS(f[0].header).celestial,f[0].data.copy())
tile_names=["LMC_c45_T09","LMC_c47_T08"]


def masked_gaussian(image,sigma):
    finite=np.isfinite(image)
    support=gaussian_filter(finite.astype(float),sigma,mode="constant")
    signal=gaussian_filter(np.where(finite,image,0.),sigma,mode="constant")
    return np.divide(signal,support,out=np.full_like(signal,np.nan),where=support>=.92)


def discover(image):
    label,wcs,data,scale=image
    compact=masked_gaussian(data,.28/scale)-masked_gaussian(data,.85/scale)
    score=np.where(np.isfinite(compact),compact,-np.inf)
    d=int(np.ceil(1.7/scale))
    valid=(score==maximum_filter(score,size=2*d+1,mode="constant",cval=-np.inf))&(score>0)
    y,x=np.where(valid)
    rank=np.argsort(score[y,x],kind="stable")[::-1]
    result=[]
    for i in rank:
        point=wcs.pixel_to_world(int(x[i]),int(y[i]))
        focus_dist=float(point.separation(focus).arcsec)
        if focus_dist>13. or float(np.min(point.separation(gaia).arcsec))<.8:
            continue
        if any(existing[0].separation(point).arcsec<2.1 for existing in result):
            continue
        result.append((point,float(score[y[i],x[i]]),focus_dist))
        if len(result)==16:
            break
    return result


def estimate(image,where,injection=None):
    label,wcs,data,scale=image
    px,py=wcs.world_to_pixel(where)
    cx,cy=int(round(float(px))),int(round(float(py)))
    half=int(np.ceil(2.45/scale))+1
    if not (half<=cy<data.shape[0]-half and half<=cx<data.shape[1]-half):
        return dict(status="boundary")
    axis_x=(np.arange(cx-half,cx+half+1)-px)*scale
    axis_y=(np.arange(cy-half,cy+half+1)-py)*scale
    x,y=np.meshgrid(axis_x,axis_y)
    d=np.hypot(x,y)
    values=data[cy-half:cy+half+1,cx-half:cx+half+1]
    good=(d<=2.4)&np.isfinite(values)
    if int(good.sum())<.85*int((d<=2.4).sum()):
        return dict(status="coverage",fraction=float(good.sum()/(d<=2.4).sum()))
    xx,yy,z=x[good],y[good],values[good]
    border=(d[good]>=1.7)
    a=np.column_stack((np.ones(len(z)),xx,yy))
    plane=np.linalg.lstsq(a[border],z[border],rcond=None)[0]
    residual=z-a@plane
    level=np.median(residual[border])
    dispersion=1.4826*np.median(np.abs(residual[border]-level))
    if not np.isfinite(dispersion) or dispersion<=0:
        return dict(status="badNoise")
    if injection is not None:
        width, amplitude = injection
        z=z+dispersion*amplitude*np.exp(-4*np.log(2)*(xx**2+yy**2)/width**2)
        plane=np.linalg.lstsq(a[border],z[border],rcond=None)[0]
        residual=z-a@plane
        level=np.median(residual[border])
        dispersion=1.4826*np.median(np.abs(residual[border]-level))
    scaled=(z-plane[0])/dispersion
    initial=np.r_[0,plane[1:]/dispersion,max(0.,np.percentile(residual,95)/dispersion),0,0,.9]

    def model(theta):
        base,slope_x,slope_y,peak,x0,y0,width=theta
        g=np.exp(-4*np.log(2)*((xx-x0)**2+(yy-y0)**2)/width**2)
        return base+slope_x*xx+slope_y*yy+peak*g

    fit=least_squares(lambda theta:model(theta)-scaled,initial,
                     bounds=([-np.inf,-np.inf,-np.inf,0,-.52,-.52,.25],
                             [np.inf,np.inf,np.inf,np.inf,.52,.52,2.4]),max_nfev=100)
    t=fit.x
    fitted_x=t[4]/scale+px
    fitted_y=t[5]/scale+py
    world=wcs.pixel_to_world(fitted_x,fitted_y)
    rmse=float(np.sqrt(np.mean((model(t)-scaled)**2)))
    width_hit=not .26<t[6]<2.39
    max_center=float(np.hypot(t[4],t[5]))
    status="accepted"
    if not fit.success or width_hit or max_center>.55 or t[3]<5 or rmse>3:
        status="rejected"
    return dict(status=status,peakOverOuterMAD=float(t[3]),coreFwhmArcsec=float(t[6]),
                centerShiftArcsec=max_center,residualRmsOverOuterMAD=rmse,
                raDeg=float(world.ra.deg),decDeg=float(world.dec.deg),pixelScaleArcsec=scale)


# Centred injected profile checks the estimator on an independent flat pixel grid.
w=WCS(naxis=2)
w.wcs.crpix=[31.,31.]
w.wcs.crval=[84.64,-69.10]
w.wcs.cdelt=[-.2/3600.,.2/3600.]
w.wcs.ctype=["RA---TAN","DEC--TAN"]
yy,xx=np.meshgrid(np.arange(61),np.arange(61),indexing="ij")
rng=np.random.default_rng(16)
model=5+.03*(xx-30)+34*np.exp(-4*np.log(2)*(((xx-30)*.2)**2+((yy-30)*.2)**2)/1.1**2)
control=estimate(local("synthetic",w,model+rng.normal(0,.35,model.shape)),w.pixel_to_world(30,30))
if control["status"]!="accepted" or abs(control["coreFwhmArcsec"]-1.1)>.05:
    raise ValueError(f"Injected compact source not recovered: {control}")

reports=[]
for first,second in (("A818","A785"),("C003","C037")):
    candidates=discover(maps[first])
    result=[]
    for sky,score,offset in candidates:
        labels=(first,second,*tile_names)
        fits_by={name:estimate(maps[name],sky) for name in labels}
        accepted=all(measure["status"]=="accepted" for measure in fits_by.values())
        max_delta=None
        if accepted:
            centers=SkyCoord([v["raDeg"] for v in fits_by.values()]*u.deg,
                             [v["decDeg"] for v in fits_by.values()]*u.deg)
            max_delta=float(np.max(centers[:,None].separation(centers[None,:]).arcsec))
            accepted=max_delta<=.65
        record=dict(raDeg=float(sky.ra.deg),decDeg=float(sky.dec.deg),score=score,
                    fromOriginalCenterArcsec=offset,measurements=fits_by,
                    centersMaxSeparationArcsec=max_delta,acceptedAll=accepted)
        result.append(record)
    reports.append(dict(discovery=first,heldOutMuse=second,rows=result))
injection_results=[]
for entry in reports:
    labels=(entry["discovery"],entry["heldOutMuse"],*tile_names)
    eligible=[row for row in entry["rows"] if all(row["measurements"][label]["status"]
              not in ("boundary","coverage","badNoise") for label in labels)]
    for width in (.8,1.2,1.6):
        for amplitude in (5.,8.,12.):
            paired=0
            by_product={label:0 for label in labels}
            rows=[]
            for row in eligible:
                sky=SkyCoord(row["raDeg"]*u.deg,row["decDeg"]*u.deg)
                measurements={label:estimate(maps[label],sky,(width,amplitude)) for label in labels}
                ok={label:v["status"]=="accepted" and abs(v["coreFwhmArcsec"]-width)<=.25
                    and v["centerShiftArcsec"]<=.30 for label,v in measurements.items()}
                for label in labels:
                    by_product[label]+=ok[label]
                paired+=all(ok.values())
                rows.append(dict(raDeg=row["raDeg"],decDeg=row["decDeg"],validByProduct=ok))
            injection_results.append(dict(discovery=entry["discovery"],injectedFwhmArcsec=width,
                injectedPeakOverOriginalOuterMAD=amplitude,eligible=len(eligible),
                pairedRecovery=paired,recoveryByProduct=by_product,rows=rows))
report=dict(schema="BKL046_30DOR_COMPACT_LINE_CORE_FEASIBILITY_WITH_INJECTIONS_V2",
            injections=injection_results,
            bandAngstrom=bands,discoveryFwhmProxySigmaArcsec=[.28,.85],focusRadiusArcsec=13.,
            calibrationControl=control,results=reports,nativeExecutions=0,
            scientificClosures=0,commonPSFQualified=False)
with (out/"riscontro-iniezioni.json").open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True),file=f)
for entry in reports:
    labels=(entry["discovery"],entry["heldOutMuse"],*tile_names)
    print(entry["discovery"],len(entry["rows"]),
          {label:sum(x["measurements"][label]["status"]=="accepted" for x in entry["rows"])
           for label in labels},sum(row["acceptedAll"] for row in entry["rows"]))