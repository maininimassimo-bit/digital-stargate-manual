"""Compare barycentric H-alpha indices from independent GMOS and MUSE observations."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import warnings

root,runtime,out=map(Path,sys.argv[1:])
h=root.parent
sys.path[:0]=[str(runtime),str(h/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy")]
import numpy as np
from astropy import units as u
from astropy.constants import c
from astropy.coordinates import EarthLocation, SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.utils import iers
from astropy.wcs import FITSFixedWarning,WCS
from scipy.ndimage import gaussian_filter1d

iers.conf.auto_download=False
warnings.filterwarnings("ignore",category=FITSFixedWarning)
target=SkyCoord(77.168554053,-68.765457977,unit="deg")
site=EarthLocation.from_geodetic(-70.736693333333*u.deg,-30.24075*u.deg,2722*u.m)
pins={
    "cuts":("BKL046-SPCC-NGC1850-MUSE-epoche-v686/ritagli.json","f2e70e36cc92dc918c8f61c019bb69bb96510f769e0e65a8a96f3cf000acaf75"),
    "astrometry":("BKL046-SPCC-NGC1850-MUSE-epoche-v686/riscontro.json","ff505c442b5981c9362d8218764c3b2a662edfbcb20acf4e8aa56160ca4de6cc"),
    "parameters":("BKL046-SPCC-NGC1850-MUSE-colori-epoca-v687/riscontro.json","52d504c9a1c62c1d271004a34ae4ceecf91e4ac6084a266b7161a84883eb3e2d"),
    "neighbors":("BKL046-SPCC-NGC1850-MUSE-affollamento-v690/riscontro.json","297a8f9e682ff15a09d923cd1f164eaa890c4d48b63648392e8ac1f96d3e726a"),
    "gmos":(str(root.relative_to(h)/"fondo-spaziale-halfa-gmos.json"),"665f131152a91f675b5fb32644611ee41a21bf8b7d62f923a43c3712c7b05c72"),
}
def pinned(path,wanted):
    content=path.read_bytes()
    if hashlib.sha256(content).hexdigest()!=wanted:
        raise ValueError(f"{path.name}: digest differs")
    return content
inputs={key:json.loads(pinned(h/rel,digest)) for key,(rel,digest) in pins.items()}
geometry={(v["product"],d["sourceId"]):d["cutoutCenterWorld"] for v in inputs["astrometry"]["products"]
          if v["registrationQualified"] for d in v["diagnostic"]["targetDiagnostic"] if d["coveredAndMatched"]}
target_id="4661271076597871488"
lookups={target_id:617,"4661271072268077952":61}
windows={"full":[6549.,6584.],"core":[6564.,6572.],"blue":[6549.,6564.],"red":[6572.,6584.]}
common=np.arange(6509,6605.001,.25)

def sensitivity(wave,flux,allow_offset):
    if not np.isfinite(flux).all() or np.max(np.diff(wave))>1.3 or wave.min()>common.min()-1.2 or wave.max()<common.max()+1.2:
        # The comparison grid is shortened to the interpolation range shared by all profiles.
        comparison=np.arange(6511,6604.001,.25)
    else:
        comparison=common
    if not np.isfinite(flux).all() or np.max(np.diff(wave))>1.3:
        raise ValueError("Spectral stencil has invalid samples")
    results=[]
    for offset in ((-.85,0.,.85) if allow_offset else (0.,)):
        if wave.min()+offset>comparison.min() or wave.max()+offset<comparison.max():
            raise ValueError("Insufficient supported spectral coverage")
        gridded=np.interp(comparison,wave+offset,flux)
        for width in (0.,1.5,2.5):
            data=gaussian_filter1d(gridded,width/.25) if width else gridded
            window=((comparison>=6515)&(comparison<=6540))|((comparison>=6593)&(comparison<=6601))
            coeff=np.polyfit(comparison[window]-6568,data[window],1)
            norm=data/np.polyval(coeff,comparison-6568)
            row={"additionalSigmaAngstrom":width,"extraWavelengthOffsetAngstrom":offset}
            for label,(a,b) in windows.items():
                mask=(comparison>=a)&(comparison<=b)
                row[label]=float(np.trapezoid(1-norm[mask],comparison[mask]))
            results.append(row)
    return results

def moffat(x,y,dx,dy,fwhm,beta):
    alpha=fwhm/(2*np.sqrt(2**(1/beta)-1))
    return (beta-1)/(np.pi*alpha**2)*(1+((x-dx)**2+(y-dy)**2)/alpha**2)**(-beta)

def muse(cut):
    key,sid=cut["product"],cut["sourceId"]
    path=h/"BKL046-SPCC-NGC1850-MUSE-epoche-v686"/cut["name"]
    with fits.open(BytesIO(pinned(path,cut["sha256"])),memmap=False) as ff:
        primary=ff[0].header
        data,var=ff["DATA"].data,ff["STAT"].data
        hd=ff["DATA"].header
        if primary["SPECSYS"]!="BARYCENT" or hd["CTYPE3"]!="AWAV":
            raise ValueError("Unexpected MUSE spectral frame")
        wave=hd["CRVAL3"]+(np.arange(data.shape[0])+1-hd["CRPIX3"])*hd["CD3_3"]
        use=(wave>=6504)&(wave<=6610)
        wave,data,var=wave[use],data[use],var[use]
        wcs=WCS(hd,naxis=2)
        cx,cy=wcs.all_world2pix([geometry[(key,sid)]],0)[0]
        scale=3600*np.sqrt(abs(np.linalg.det(wcs.pixel_scale_matrix)))
        mjd=[primary["MJD-OBS"],primary["MJD-END"]]
        date=primary["DATE-OBS"]
    yy,xx=np.mgrid[:data.shape[1],:data.shape[2]]
    xx,yy=(xx-cx)*scale,(yy-cy)*scale
    methods=[]
    for model in ("1.05/2.5/1","1.05/3.5/1","1.05/2.5/2"):
        _,beta,order=map(float,model.split("/"))
        anchor=inputs["parameters"]["models"][key][sid][model]["filters"]["F656N"]
        dx,dy=anchor["centroidArcsec"]
        fwhm=anchor["fwhmArcsec"]
        for radius in (2.65,2.85):
            patch=np.hypot(xx,yy)<=radius
            x,y=xx[patch],yy[patch]
            sky=[np.ones(x.size),x,y]
            if order==2:
                sky.extend((x*x,x*y,y*y))
            z=moffat(x,y,dx,dy,fwhm,beta)
            variants={"single":[z,*sky]}
            if sid==target_id:
                peaks=inputs["neighbors"]["matchedPeaksXYArcsecAndContinuumRelativeHeight"][key]
                sources=[moffat(x,y,a,b,fwhm,beta) for a,b,_ in peaks]
                variants["joint"]=[z,*sky,*sources]
            for label,components in variants.items():
                design=np.column_stack(components)
                if np.linalg.cond(design/np.linalg.norm(design,axis=0))>1000:
                    raise ValueError("Spatial model ill-conditioned")
                flux=[]
                for image,variance in zip(data[:,patch],var[:,patch],strict=True):
                    valid=np.isfinite(image)&np.isfinite(variance)&(variance>0)
                    if sum(valid)<max(20,len(x)//2):
                        raise ValueError("Insufficient supported pixels")
                    weights=1/np.sqrt(variance[valid])
                    coef,_,rank,_=np.linalg.lstsq(design[valid]*weights[:,None],image[valid]*weights,rcond=None)
                    if rank!=design.shape[1]:
                        raise ValueError("Singular spatial model")
                    flux.append(float(coef[0]))
                metrics=sensitivity(wave,np.array(flux),False)
                methods.append({"psf":model,"radiusArcsec":radius,"neighbors":label,"flux":flux,"indices":metrics})
    return {"instrument":"MUSE","file":path.name,"sha256":cut["sha256"],"source":lookups[sid],"mjd":mjd,
            "date":date,"recordedSpectralFrame":"BARYCENT","airWavelength":wave.tolist(),"variants":methods}

def gmos(rec):
    raw=root/rec["file"]
    with fits.open(BytesIO(pinned(raw,rec["rawSha256"])),memmap=False) as ff:
        primary=ff[0].header
        time=Time(primary["DATE-OBS"]+"T"+primary["UTSTART"],format="isot",scale="utc")
        time+=.5*primary["EXPTIME"]*u.s
        vcorr=target.radial_velocity_correction(obstime=time,location=site).to(u.km/u.s)
    wave=np.array(rec["airWavelengthAngstrom"])*(1+(vcorr/c).decompose().value)
    variants=[]
    for variant in rec["variants"]:
        if variant["method"] not in ("bothNear","bothWide","bothWideQuadratic"):
            continue
        flux=np.array(variant["normalizedProfile"])
        metrics=sensitivity(wave,flux,True)
        variants.append({"background":variant["method"],"indices":metrics})
    return {"instrument":"GMOS-S","file":raw.name,"sha256":rec["rawSha256"],"source":rec["source"],
            "date":time.isot,"barycentricVelocityCorrectionKms":float(vcorr.value),"airWavelength":wave.tolist(),"variants":variants}

outputs=[muse(cut) for cut in inputs["cuts"]]+[gmos(rec) for rec in inputs["gmos"]["results"]]
for row in outputs:
    bounds={}
    for name in windows:
        vals=[item[name] for v in row["variants"] for item in v["indices"]]
        bounds[name]=[min(vals),max(vals)]
    row["indexSpansAngstrom"]=bounds
    print(row["instrument"],row["date"],row["source"],{k:[round(v,3) for v in a] for k,a in bounds.items()},flush=True)
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"scope":"Differential indices across different epochs and apertures. Additional smoothing tests resolution sensitivity, without assuming identical LSF.",
               "observatoryCoordinates":"https://www2.gemini.edu/observing/telescopes-and-sites/sites","inputPins":pins,
               "windowsAngstrom":windows,"results":outputs},f,indent=2,sort_keys=True)
    f.write("\n")
