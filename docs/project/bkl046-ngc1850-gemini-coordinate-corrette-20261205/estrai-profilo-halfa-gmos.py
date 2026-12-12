"""Extract a differential Gemini H-alpha profile with fixed spatial registration."""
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
from scipy.optimize import least_squares
from scipy.special import ndtr

warnings.filterwarnings("ignore",category=FITSFixedWarning,message=".*RADECSYS.*")
target=SkyCoord(77.168554053,-68.765457977,unit="deg")
profile_source=root/"registro-e-decomposizione-hst.json"
arc_source=root/"stima-mosaico-archi-gmos.json"
registration=json.loads(profile_source.read_bytes())["fitDiagnostics"]
arcs=json.loads(arc_source.read_bytes())["arcs"]
flat_records=[r for r in json.loads((root/"archi-flat-gemini.json").read_bytes()) if r["OBSTYPE"]=="FLAT"]
records=sum([json.loads((root/name).read_bytes()) for name in ("grezzi-gemini.json","grezzi-gemini-dither.json")],[])
airglow=[6300.304,6363.776]
variant_table=[("earlyFlatCompact",0,1.8,1,0),("lateFlatCompact",1,1.8,1,0),
               ("earlyFlatWideQuadratic",0,2.4,2,0),("lateFlatWideQuadratic",1,2.4,2,0),
               ("noFlatCompact",None,1.8,1,0),("earlyFlatOtherPhotometry",0,1.8,1,5)]

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def verified(filename,sha):
    path=root/filename
    if digest(path)!=sha:
        raise ValueError(f"{filename}: digest mismatch")
    return path

def col(value):
    a,b,_,_=map(int,re.findall(r"\d+",value))
    return slice(a-1,b)

def corrected(hdu,rows):
    data=np.asarray(hdu.data[rows,col(hdu.header["DATASEC"])],dtype=float)
    return data-np.median(hdu.data[rows,col(hdu.header["BIASSEC"])],axis=1)[:,None]

def flat_pixel_response(flat):
    smooth=gaussian_filter(flat,sigma=(3,8),mode="nearest")
    if np.min(smooth)<=0:
        raise ValueError("Flat local normalization is undefined")
    return flat/smooth

def airglow_fit(wave,sky,reference):
    mask=abs(wave-reference)<=7.5
    x=wave[mask]-reference
    y=sky[mask]
    if len(x)<12 or np.max(np.diff(x))>1.3:
        return {"referenceAngstromAir":reference,"valid":False,"reason":"detector discontinuity"}
    outside=abs(x)>5
    continuum=np.median(y[outside])
    height=float(np.max(y)-continuum)
    if height <= 0:
        return {"referenceAngstromAir":reference,"valid":False,"reason":"no positive peak"}
    def residual(p):
        a,b,h,c,s=p
        return a+b*x+h*np.exp(-.5*((x-c)/s)**2)-y
    result=least_squares(residual,[continuum,0,height,0,1.55],bounds=([-np.inf,-np.inf,0,-4,.6],[np.inf,np.inf,np.inf,4,3.8]))
    _,_,amp,shift,sigma=result.x
    noise=float(np.sqrt(np.mean(result.fun**2)))
    valid=bool(result.success and abs(shift)<3.8 and .65<sigma<3.7 and amp>5*noise)
    return {"referenceAngstromAir":reference,"valid":valid,"centroidOffsetAngstrom":float(shift),
            "sigmaAngstrom":float(sigma),"peakOverResidualRms":float(amp/max(noise,1e-8))}

def metrics(wave, counts):
    continuum=(((wave>=6515)&(wave<=6540))|((wave>=6593)&(wave<=6603)))&np.isfinite(counts)
    if sum(continuum)<31:
        return {"available":False,"reason":"continuum windows incomplete"}, None
    coeff=np.polyfit(wave[continuum]-6568,counts[continuum],1)
    baseline=np.polyval(coeff,wave-6568)
    clip=(wave>=6548)&(wave<=6585)
    if np.max(np.diff(wave[clip]))>1.25 or not np.all(baseline[clip]>0) or not np.isfinite(counts[clip]).all():
        return {"available":False,"reason":"continuum sign or discontinuity"}, None
    ratio=counts/baseline
    x=np.r_[6549.,wave[(wave>6549)&(wave<6584)],6584.]
    line=1-np.interp(x,wave,ratio)
    return {"available":True,"absorptionIndexAngstrom":float(np.trapezoid(line,x)),
            "integrationWindowAngstromAir":[6549.,6584.],
            "medianContinuumCounts":float(np.median(baseline[clip]))},ratio

reports=[]
for rec in sorted(records,key=lambda item:item["file"]):
    if rec["file"] in ("S20241228S0086.fits","S20241228S0087.fits"):
        continue
    path=verified(rec["file"],rec["sha256"])
    source_id=617 if path.stem[-2:] in ("88","89") else 61
    with ExitStack() as stack:
        ff=stack.enter_context(fits.open(path,memmap=False))
        central=float(ff[0].header["CENTWAVE"])
        if ff[0].header["DATALAB"]!=rec["dataset"]:
            raise ValueError(path.name)
        flat_specs=sorted((r for r in flat_records if r["CENTWAVE"]==central),key=lambda r:r["UTSTART"])
        if len(flat_specs)!=2:
            raise ValueError("Need early and late flat")
        flats=[stack.enter_context(fits.open(verified(r["file"],r["fitsSha256"]),memmap=False)) for r in flat_specs]
        solution=next(r["solution"] for r in reversed(arcs) if r["centralAngstrom"]==10*central)
        wavelength=[]
        sky=[]
        excludedFlatSamples=[]
        signals={r[0]:[] for r in variant_table}
        for amp,hdu in enumerate(ff[1:5],1):
            h=hdu.header
            xx=col(h["DATASEC"])
            x0=int(re.findall(r"\d+",h["DETSEC"])[0])
            coordinates=(x0-1)/2+np.arange(xx.stop-xx.start)
            wave=np.polyval(solution["quadratic"],coordinates-solution["origin"])
            use=(wave>=6270)&(wave<=6611)&(np.arange(len(wave))>=2)&(np.arange(len(wave))<len(wave)-2)
            if not np.any(use):
                continue
            wcs=WCS(h,naxis=2)
            _,nominal=wcs.world_to_pixel(target)
            scale=3600*float(np.hypot(h["CD1_2"],h["CD2_2"]))
            yy=np.arange(round(float(nominal))-82,round(float(nominal))+83)
            y=(yy-float(nominal))*scale
            data=corrected(hdu,yy)
            variants=[flat_pixel_response(corrected(f[amp],yy)) for f in flats]
            quality=np.logical_and.reduce([(v>.3)&(v<2.5) for v in variants])
            excludedFlatSamples.append({"amp":amp,"bad":int(np.count_nonzero(~quality[:,use])),"total":int(quality[:,use].size)})
            sky.append(np.median(data[(abs(y-1.85)>=4.5)&(abs(y-1.85)<=11),:][:,use],axis=0))
            wavelength.append(wave[use])
            for name,which,width,degree,diag in variant_table:
                _,dy,fwhm=registration[diag]["dxDyFwhmArcsec"]
                center=dy if source_id==617 else dy-.378
                sigma=fwhm/2.35482
                distance=y-center
                include=abs(distance)<=width
                selected=distance[include]
                psf=ndtr((selected+.5*scale)/sigma)-ndtr((selected-.5*scale)/sigma)
                design=np.column_stack([psf]+[selected**i for i in range(degree+1)])
                block=data[include,:][:,use]
                keep=quality[include,:][:,use]
                response=variants[which][include,:][:,use] if which is not None else np.ones(keep.shape)
                flux=[]
                for idx in range(block.shape[1]):
                    good=keep[:,idx]&np.isfinite(block[:,idx])
                    if np.count_nonzero(good& (abs(selected)<.5))<4 or np.count_nonzero(good)<12:
                        flux.append(np.nan)
                        continue
                    coeff,_,rank,_=np.linalg.lstsq(design[good],block[good,idx]/response[good,idx],rcond=None)
                    flux.append(coeff[0] if rank==design.shape[1] else np.nan)
                signals[name].append(np.array(flux))
        wave=np.concatenate(wavelength)
        order=np.argsort(wave)
        wave=wave[order]
        sky=np.concatenate(sky)[order]
        checks=[airglow_fit(wave,sky,line) for line in airglow]
        offsets=[check["centroidOffsetAngstrom"] for check in checks if check["valid"]]
        shift=float(np.median(offsets)) if offsets and np.ptp(offsets)<1.1 else None
        corrected_wave=wave-shift if shift is not None else wave
        traces=[]
        for name,_,_,_,_ in variant_table:
            count=np.concatenate(signals[name])[order]
            result,normal=metrics(corrected_wave,count)
            selected=(corrected_wave>=6495)&(corrected_wave<=6608)
            traces.append({"method":name,"index":result,"counts":[float(v) if np.isfinite(v) else None for v in count[selected]],
                           "normalizedContinuum":[float(v) if np.isfinite(v) else None for v in normal[selected]] if normal is not None else None})
        report={"file":path.name,"sha256":rec["sha256"],"centralNm":central,"catalogSource":source_id,
                "flatFiles":[{"name":r["file"],"sha256":r["fitsSha256"]} for r in flat_specs],
                "excludedFlatSamples":excludedFlatSamples,"skyLineChecks":checks,"appliedAirglowOffsetAngstrom":shift,
                "airWavelengthAngstrom":corrected_wave[selected].tolist(),"variants":traces}
        reports.append(report)
        print(path.name,shift,[check["valid"] for check in checks],
              [round(trace["index"].get("absorptionIndexAngstrom",-999),3) for trace in traces],flush=True)

with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"scope":"Differential count profile only, with local polynomial sky and matched flat variants; no absolute response or uncertainty from flux calibration.",
               "arcSolutionSha256":digest(arc_source),"spatialRegistrationSha256":digest(profile_source),
               "oxygenReference":"https://ntrs.nasa.gov/api/citations/20060052477/downloads/20060052477.pdf",
               "airglowControlReference":"https://www2.gemini.edu/instrumentation/gmos/data-reduction",
               "exposures":reports},f,indent=2,sort_keys=True)
    f.write("\n")

