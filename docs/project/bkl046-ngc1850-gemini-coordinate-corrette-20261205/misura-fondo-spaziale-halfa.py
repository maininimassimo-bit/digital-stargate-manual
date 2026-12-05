"""Measure off-trace H-alpha and test held-out spatial backgrounds on real GMOS poses."""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import sys
import warnings

root,runtime,out=map(Path,sys.argv[1:])
sys.path[:0]=[str(runtime),str(root.parent/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy")]
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
from scipy.ndimage import gaussian_filter
from scipy.special import ndtr

warnings.filterwarnings("ignore",category=FITSFixedWarning,message=".*RADECSYS.*")
target=SkyCoord(77.168554053,-68.765457977,unit="deg")
profile_source=root/"registro-e-decomposizione-hst.json"
arc_source=root/"stima-mosaico-archi-gmos.json"
old_source=root/"profilo-halfa-gmos.json"
astro=json.loads(profile_source.read_bytes())["fitDiagnostics"][0]
arcs=json.loads(arc_source.read_bytes())["arcs"]
old=json.loads(old_source.read_bytes())["exposures"]
nearby=[r for r in json.loads((root/"archi-flat-gemini.json").read_bytes()) if r["OBSTYPE"]=="FLAT"]

def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def verified(filename,digest):
    p=root/filename
    if sha(p)!=digest:
        raise ValueError(f"{filename}: digest mismatch")
    return p

def col(value):
    a,b,_,_=map(int,re.findall(r"\d+",value))
    return slice(a-1,b)

def corrected(hdu,rows):
    data=np.asarray(hdu.data[rows,col(hdu.header["DATASEC"])],dtype=float)
    return data-np.median(hdu.data[rows,col(hdu.header["BIASSEC"])],axis=1)[:,None]

def continuum(wave,signal,windows):
    mask=np.logical_or.reduce([(wave>=a)&(wave<=b) for a,b in windows])
    if mask.sum()<10:
        raise ValueError("Too few continuum samples")
    spectral=np.column_stack([np.ones(mask.sum()),wave[mask]-6568])
    coeff=np.linalg.lstsq(spectral,signal[...,mask].T,rcond=None)[0]
    return (np.column_stack([np.ones(len(wave)),wave-6568])@coeff).T

def integrate(wave,signal,a,b):
    if wave.min()>a or wave.max()<b:
        raise ValueError("Missing supported wavelength window")
    chosen=(wave>a)&(wave<b)
    x=np.r_[a,wave[chosen],b]
    if np.max(np.diff(x))>1.3:
        raise ValueError("Gap intersects integration window")
    if signal.ndim==1:
        return float(np.trapezoid(np.interp(x,wave,signal),x))
    return np.array([np.trapezoid(np.interp(x,wave,row),x) for row in signal])

def index(wave,flux,a,b):
    reference=continuum(wave,flux,[(6515,6540),(6593,6603)])
    if np.any(reference[(wave>=a-1.1)&(wave<=b+1.1)]<=0):
        return None
    return integrate(wave,1-flux/reference,a,b)

def run(record):
    path=verified(record["file"],record["sha256"])
    central=record["centralNm"]
    solution=next(r["solution"] for r in reversed(arcs) if r["centralAngstrom"]==10*central)
    flat_spec=min((r for r in nearby if r["CENTWAVE"]==central),key=lambda r:r["UTSTART"])
    _,dy,fwhm=astro["dxDyFwhmArcsec"]
    center=dy if record["catalogSource"]==617 else dy-.378
    sigma=fwhm/2.35482
    # Common along-slit grid relative to the registered photocentre.
    step=.16
    y=step*np.arange(-145,146)
    samples=[]
    waves=[]
    with ExitStack() as stack:
        ff=stack.enter_context(fits.open(path,memmap=False))
        flat=stack.enter_context(fits.open(verified(flat_spec["file"],flat_spec["fitsSha256"]),memmap=False))
        for amp,hdu in enumerate(ff[1:5],1):
            h=hdu.header
            xx=col(h["DATASEC"])
            x0=int(re.findall(r"\d+",h["DETSEC"])[0])
            xpos=(x0-1)/2+np.arange(xx.stop-xx.start)
            wavelength=np.polyval(solution["quadratic"],xpos-solution["origin"])
            use=(wavelength>=6504)&(wavelength<=6607)
            if not np.any(use):
                continue
            _,nominal=WCS(h,naxis=2).world_to_pixel(target)
            scale=3600*float(np.hypot(h["CD1_2"],h["CD2_2"]))
            yy=np.arange(round(float(nominal))-180,round(float(nominal))+190)
            native_y=(yy-float(nominal))*scale-center
            data=corrected(hdu,yy)
            lamp=corrected(flat[amp],yy)
            lamp_smooth=gaussian_filter(lamp,sigma=(3,8),mode="nearest")
            response=(lamp/lamp_smooth)[:,use]
            if np.any(response<=.3) or np.any(response>2.5):
                raise ValueError("Flat outlier in H-alpha stencil")
            corrected_data=data[:,use]/response
            samples.append(np.array([np.interp(y,native_y,c) for c in corrected_data.T]).T)
            waves.append(wavelength[use])
    wave=np.concatenate(waves)
    order=np.argsort(wave)
    wave=wave[order]
    image=np.concatenate(samples,axis=1)[:,order]
    if np.max(np.diff(wave))>1.3:
        raise ValueError("Detector gap in H-alpha stencil")
    scale_fit=continuum(wave,image,[(6547,6556),(6579,6587)])
    narrow=integrate(wave,image-scale_fit,6564.,6572.)
    continuum_level=np.median(scale_fit[:,(wave>=6559)&(wave<=6576)],axis=1)
    modes=[("left",(-4.8,-1.28),0),("right",(1.28,4.8),0),("bothNear",(1.28,2.88),1),
           ("bothWide",(1.6,4.8),1),("bothWideQuadratic",(1.6,4.8),2),("bothOuter",(3.04,5.6),1)]
    variants=[]
    psf=(ndtr((y+.5*step)/sigma)-ndtr((y-.5*step)/sigma))
    for label,(lo,hi),degree in modes:
        hold=abs(y)<=1.
        include=((y>=lo)&(y<=hi)) if label in ("left","right") else ((abs(y)>=lo)&(abs(y)<=hi))
        coeff=np.polynomial.polynomial.polyfit(y[include],image[include],degree)
        background=np.polynomial.polynomial.polyval(y[hold],coeff).T
        flux=psf[hold]@(image[hold]-background)/(psf[hold]@psf[hold])
        adaptive=continuum(wave,flux,[(6515,6540),(6593,6603)])
        central_factor=float(np.interp(6568.,wave,adaptive))
        variants.append({"method":label,"fitRows":int(include.sum()),
                         "fullIndexAngstrom":index(wave,flux,6549.,6584.),
                         "coreIndexAngstrom":index(wave,flux,6564.,6572.),
                         "blueWingIndexAngstrom":index(wave,flux,6549.,6564.),
                         "redWingIndexAngstrom":index(wave,flux,6572.,6584.),
                         "continuumCountsNear6568":central_factor,
                         "backgroundCoreEquivalentCounts":integrate(wave,psf[hold]@background/(psf[hold]@psf[hold]),6564.,6572.),
                         "normalizedProfile":(flux/adaptive).tolist() if np.all(adaptive>0) else None})
    old_best=record["variants"][0]
    prior_wave=np.array(record["airWavelengthAngstrom"])
    old_flux=np.array(old_best["normalizedContinuum"],dtype=float)
    old_widths={label:integrate(prior_wave,1-old_flux,a,b) for label,a,b in
                [("full",6549.,6584.),("core",6564.,6572.),("blueWing",6549.,6564.),("redWing",6572.,6584.)]}
    bins=[]
    for a,b in [(-12,-8),(-8,-5),(-5,-2.5),(-2.5,-1.28),(-1.,1.),(1.28,2.5),(2.5,5),(5,8),(8,12)]:
        use=(y>=a)&(y<b)
        bins.append({"fromToArcsec":[a,b],"rows":int(use.sum()),
                     "medianLineExcessCountAngstrom":float(np.median(narrow[use])),
                     "medianContinuumCounts":float(np.median(continuum_level[use]))})
    return {"file":record["file"],"source":record["catalogSource"],"rawSha256":record["sha256"],
            "flatSha256":flat_spec["fitsSha256"],"previousSimultaneousExtractionWidths":old_widths,
            "spatialBins":bins,"relativeRowsArcsec":y.tolist(),"coreExcessPerRow":narrow.tolist(),
            "continuumPerRow":continuum_level.tolist(),"airWavelengthAngstrom":wave.tolist(),"variants":variants}

results=[]
for rec in old:
    r=run(rec)
    results.append(r)
    print(r["file"],r["previousSimultaneousExtractionWidths"],
          [(v["method"],{key:round(v[key],3) if v[key] is not None else None
                          for key in ("fullIndexAngstrom","coreIndexAngstrom","blueWingIndexAngstrom","redWingIndexAngstrom")}) for v in r["variants"]],
          [round(v["medianLineExcessCountAngstrom"],2) for v in r["spatialBins"]],flush=True)

with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"scope":"Off-trace spatial background comparisons and core/wing integrals. Off-trace spectra include unresolved stellar light and any nebular component.",
               "arcSha256":sha(arc_source),"registrationSha256":sha(profile_source),"previousExtractionSha256":sha(old_source),
               "results":results},f,indent=2,sort_keys=True)
    f.write("\n")
