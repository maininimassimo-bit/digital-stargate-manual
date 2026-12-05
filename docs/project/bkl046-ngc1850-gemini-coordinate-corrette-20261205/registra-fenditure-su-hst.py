"""Register three long-slit placements to independent HST photometry."""
import csv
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
from scipy.ndimage import gaussian_filter1d,median_filter
from scipy.optimize import minimize
from scipy.special import ndtr

warnings.filterwarnings("ignore",category=FITSFixedWarning,message=".*RADECSYS.*")
target=SkyCoord(77.168554053,-68.765457977,unit="deg")
step=.16
grid=step*np.arange(-313,314)
gaps=[0,32.25,63.65]
cal_file=root/"stima-mosaico-archi-gmos.json"
cal=json.loads(cal_file.read_bytes())["arcs"]
positions={r["file"]:r for r in json.loads((root/"fenditura-gemini.json").read_bytes())["observations"]}
records=sum([json.loads((root/name).read_bytes()) for name in ("grezzi-gemini.json","grezzi-gemini-dither.json")],[])

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def columns(value):
    a,b,_,_=map(int,re.findall(r"\d+",value))
    return slice(a-1,b)

sources=root/"catalogo-kamann-75arcsec.tsv"
sha="b7cc48c6f235b165619059d8e73e957760a4b94ec62174128c867b393c0ada49"
if digest(sources)!=sha:
    raise ValueError("Unexpected HST catalogue bytes")
rows=[r for r in sources.read_text(encoding="utf-8").splitlines() if r and not r.startswith("#")]
cat=[r for r in csv.DictReader(rows,delimiter="\t") if r["Id"].strip().isdigit()]
sky=SkyCoord([float(r["RAJ2000"]) for r in cat],[float(r["DEJ2000"]) for r in cat],unit="deg",frame="fk5").icrs
east,north=target.spherical_offsets_to(sky)
east,north=east.arcsec,north.arcsec
ids=np.array([int(r["Id"]) for r in cat])
if sum(ids==617)!=1:
    raise ValueError("Target missing or repeated")
magnitudes={name:np.array([float(r[name]) if r[name].strip() else np.nan for r in cat]) for name in ("F656n","F814w")}
profiles=[]
axis=None
for record in sorted(records,key=lambda item:item["file"]):
    path=root/record["file"]
    if digest(path)!=record["sha256"]:
        raise ValueError(path.name)
    pos=positions[path.stem]
    arc=next(r for r in reversed(cal) if r["centralAngstrom"]==10*pos["gratingCentralNm"])
    model=arc["solution"]
    output=[]
    with fits.open(path,memmap=False) as ff:
        if ff[0].header["DATALAB"]!=record["dataset"] or len(ff)!=13:
            raise ValueError(path.name)
        for amp,hdu in enumerate(ff[1:],1):
            if amp>4:
                break
            h=hdu.header
            wcs=WCS(h,naxis=2)
            cd=wcs.pixel_scale_matrix
            vx,vy=np.array([h["CD1_2"],h["CD2_2"]])
            scale=float(np.hypot(vx,vy))
            if axis is None:
                axis=np.array([vx,vy])/scale
            if np.linalg.norm(axis-np.array([vx,vy])/scale)>.001:
                raise ValueError("Slit position angle differs")
            _,nominal=wcs.world_to_pixel(target)
            xx=columns(h["DATASEC"])
            bx=columns(h["BIASSEC"])
            x0=int(re.findall(r"\d+",h["DETSEC"])[0])
            x=(x0-1)/2+np.arange(xx.stop-xx.start)
            wavelength=np.polyval(model["quadratic"],x-model["origin"])
            use=(wavelength>=6120)&(wavelength<=6500)&(np.arange(len(x))>=9)&(np.arange(len(x))<len(x)-9)
            if np.count_nonzero(use)<36:
                continue
            fitted_rows=(np.arange(hdu.data.shape[0])-nominal)*scale*3600
            raw=np.asarray(hdu.data[:,xx][:,use],dtype=float)
            bias=np.median(hdu.data[:,bx],axis=1)
            raw-=bias[:,None]
            profile=np.median(raw,axis=1)
            output.append(np.interp(grid,fitted_rows,profile))
    if len(output)<2:
        raise ValueError("Too few red profiles")
    combined=np.median(output,axis=0)
    # Remove slowly varying light and compare compact spatial structures.
    hp=combined-median_filter(combined,size=57,mode="nearest")
    profiles.append({"file":path.name,"sha256":record["sha256"],"cross":pos["nominalCrossSlitArcsec"],
                     "centwave_nm":pos["gratingCentralNm"],"profiles":len(output),"hp":hp.tolist()})
    print(path.name,len(output),flush=True)

vx,vy=axis
along=east*vx+north*vy
cross=east*vy-north*vx
cross_offsets=np.array([r["cross"] for r in profiles])
data=np.array([r["hp"] for r in profiles])
diagnostics=[]

def solve(name, train_lo, train_hi, exposure_selector):
    mags=magnitudes[name]
    use=(abs(along)<56)&(abs(cross)<13)&np.isfinite(mags)&(mags<25.5)
    sx,sy,fs=cross[use],along[use],10**(-.4*(mags[use]-17))
    if len(sy)<100:
        raise ValueError("Insufficient independent stars")
    keep=(abs(grid)>7)&(grid>=train_lo)&(grid<=train_hi)
    selected=np.array(exposure_selector,dtype=int)
    source_ids=ids[use]
    def model(params,omit=None):
        dx,dy,fwhm=params
        sigma=fwhm/2.35482
        frac=ndtr((1-sx[None,:]-cross_offsets[:,None]-dx)/sigma)-ndtr((-1-sx[None,:]-cross_offsets[:,None]-dx)/sigma)
        pos=(sy+dy-grid[0])/step
        idx=np.floor(pos).astype(int)
        fit=(idx>=0)&(idx<len(grid)-1)
        idx=idx[fit]
        sub=(pos[fit]-idx)
        predicted=[]
        for row in frac:
            w=(row*fs*(source_ids!=omit))[fit]
            line=np.bincount(idx,weights=w*(1-sub),minlength=len(grid))+np.bincount(idx+1,weights=w*sub,minlength=len(grid))
            blurred=gaussian_filter1d(line,sigma/step,mode="constant")
            predicted.append(blurred-median_filter(blurred,size=57,mode="nearest"))
        return np.array(predicted)
    def score(params):
        values=model(params)[selected][:,keep]
        obs=data[selected][:,keep]
        num=np.sum(values*obs,axis=1)
        den=np.sqrt(np.sum(values**2,axis=1)*np.sum(obs**2,axis=1))
        return float(np.mean(np.maximum(-1,num/np.maximum(den,1e-8))))
    candidates=sorted([(score((dx,dy,.86)),dx,dy) for dx in np.arange(-3,3.01,.5) for dy in np.arange(-3,3.01,.5)],reverse=True)
    opt=minimize(lambda v:-score(v),[*candidates[0][1:],.86],method="Powell",bounds=[(-3.2,3.2),(-3.2,3.2),(.45,1.65)],
                 options={"maxiter":70,"xtol":1e-4,"ftol":1e-6})
    params=opt.x if -opt.fun>=candidates[0][0] else np.array([*candidates[0][1:],.86])
    predicted=model(params)
    scores={}
    for lo,hi,label in [(-50,-7,"negative"),(7,50,"positive"),(-6,6,"central")]:
        mask=(grid>=lo)&(grid<=hi)
        scores[label]=[float(np.corrcoef(a[mask],b[mask])[0,1]) for a,b in zip(predicted,data)]
    competing=next((v for v in candidates if np.hypot(v[1]-params[0],v[2]-params[1])>=1),None)
    diag={"filter":name,"trainingArcsec":[train_lo,train_hi],"trainedExposureIndexes":selected.tolist(),
          "stars":int(len(sy)),"dxDyFwhmArcsec":params.tolist(),"trainingScore":score(params),
          "competingGridPeakAtLeastOneArcsecAway":competing,"pearsonPerExposure":scores,
          "targetModelArcsec":[float(cross[ids==617][0]+params[0]),float(along[ids==617][0]+params[1])]}
    lo,hi=1.27,3.03
    dx,dy,fwhm=params
    sigma=fwhm/2.35482
    spatial=ndtr((hi-sy-dy)/sigma)-ndtr((lo-sy-dy)/sigma)
    in_slit=ndtr((1-sx[None,:]-cross_offsets[:,None]-dx)/sigma)-ndtr((-1-sx[None,:]-cross_offsets[:,None]-dx)/sigma)
    contributions=in_slit*(spatial*fs)[None,:]
    check=(grid>=-.5)&(grid<=4.5)
    gain=np.sum(predicted[:,keep]*data[:,keep],axis=1)/np.sum(predicted[:,keep]**2,axis=1)
    variants={"all":predicted,"omit617":model(params,617),"omit61":model(params,61)}
    figures=[]
    for i,rec in enumerate(profiles):
        omitted={}
        for key, variant in variants.items():
            omitted[key]=float(np.sum((data[i,check]-gain[i]*variant[i,check])**2))
        flux=contributions[i]
        total=flux.sum()
        stable=np.argsort(flux)[-5:][::-1]
        figures.append({"file":rec["file"],"localSseWithOuterGain":omitted,
                        "derivedApertureRangeArcsec":[lo,hi],
                        "topModelApertureFractions":[[int(source_ids[k]),float(flux[k]/total)] for k in stable],
                        "target617ModelFraction":float(flux[source_ids==617].sum()/total),
                        "neighbor61ModelFraction":float(flux[source_ids==61].sum()/total)})
    diag["heldOutLocalCheck"]=figures
    print(name, train_lo, train_hi, params.tolist(), [(v["file"], round(v["target617ModelFraction"],3), round(v["neighbor61ModelFraction"],3)) for v in figures],flush=True)
    return diag

for name,lo,hi,indices in [
    ("F656n",-50,50,range(6)),
    ("F656n",-50,-7,range(6)),
    ("F656n",7,50,range(6)),
    ("F656n",-50,50,[0,2,4]),
    ("F656n",-50,50,[1,3,5]),
    ("F814w",-50,50,range(6)),
]:
    diagnostics.append(solve(name,lo,hi,indices))
report={"catalogUrl":"https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=J%2FMNRAS%2F518%2F1505%2Fngc1850&-c=77.168554053%20-68.765457977&-c.rs=75&-out.all=1&-out.max=unlimited",
        "catalogSha256":sha,"arcSolutionSha256":digest(cal_file),"axisEastNorth":axis.tolist(),"gridArcsec":grid.tolist(),
        "profiles":profiles,"fitDiagnostics":diagnostics,"targetIdentificationVerified":False}
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True)
    f.write("\n")

