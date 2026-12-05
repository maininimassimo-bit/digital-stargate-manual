"""Measure relative response of each B600 standard from its own CuAr and flat."""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import re
import sys

root,runtime,out=map(Path,sys.argv[1:])
sys.path[:0]=[str(runtime),str(root.parent/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy")]
import numpy as np
from astropy.io import fits
from scipy.ndimage import gaussian_filter,gaussian_filter1d,median_filter
from scipy.signal import find_peaks

standards=json.loads((root/"grezzi-standard-gmos.json").read_bytes())
cals=json.loads((root/"grezzi-calibrazioni-standard-completi.json").read_bytes())
refs=json.loads((root/"riferimenti-spettrofotometrici-eso.json").read_bytes())
arcs=json.loads((root/"stima-mosaico-archi-gmos.json").read_bytes())["arcs"]
line_path=root/"CuAr_GMOS.dat"
lines=np.sort([float(row.split()[0]) for row in line_path.read_text().splitlines() if row.strip() and not row.lstrip().startswith("#")])
gaps=[0,32.25,63.65]
origin=1567.5
windows=[(6140,6255),(6325,6350),(6375,6475),(6618,6665)]

def sha(p):
    with p.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()

def verified(item):
    path=root/item["file"]
    if sha(path)!=item["sha256"]:
        raise ValueError(f"{path.name}: digest mismatch")
    return path

def cols(text):
    a,b,_,_=map(int,re.findall(r"\d+",text))
    return slice(a-1,b)

def image(hdu):
    raw=np.array(hdu.data,dtype=float)
    corrected=raw[:,cols(hdu.header["DATASEC"])]-np.median(raw[:,cols(hdu.header["BIASSEC"])],axis=1)[:,None]
    return corrected,raw[:,cols(hdu.header["DATASEC"])]

def coord(h,binning,amp,n):
    x0=int(re.findall(r"\d+",h["DETSEC"])[0])
    return (x0-1)/2+(binning-2)/4+np.arange(n)*binning/2+gaps[(amp-1)//4]

def near(values):
    i=lines.searchsorted(values).clip(1,len(lines)-1)
    return lines[i-(abs(lines[i-1]-values)<abs(lines[i]-values)).astype(int)]

def fit_arc(peaks,seed,span):
    x,prominence=np.array(peaks).T
    # Match the lamp independently from the observed standard. Choose a zero point by atlas agreement.
    pivot=np.polyval(seed,x-origin)
    weights=np.log1p(prominence)
    trials=np.linspace(-12,12,241)
    def score(shift):
        values=pivot+shift
        return float(np.sum(weights*np.exp(-.5*((values-near(values))/1.1)**2)))
    best=max(trials,key=score)
    model=seed.copy()
    model[-1]+=best
    for tolerance in (2.1,1.5,1.1,1.05):
        wave=np.polyval(model,x-origin)
        match=near(wave)
        use={}
        for i in np.flatnonzero(abs(wave-match)<tolerance):
            old=use.get(match[i])
            if old is None or abs(wave[i]-match[i])<abs(wave[old]-match[old]):
                use[match[i]]=i
        indices=np.array(sorted(use.values()))
        if len(indices)<18 or np.ptp(x[indices])<1800:
            raise ValueError(f"Lamp match underconstrained at {span}: {len(indices)}")
        model=np.polyfit(x[indices]-origin,match[indices],2)
    y=x[indices]-origin
    f=match[indices]
    loo=np.array([f[i]-np.polyval(np.polyfit(np.delete(y,i),np.delete(f,i),2),y[i]) for i in range(len(f))])
    return model,{"initialZeroPointOffset":float(best),"looRms":float(np.sqrt(np.mean(loo**2))),"matched":
                  [[float(x[i]),float(match[i])] for i in indices],"polynomial":model.tolist()}

def solve(std):
    cal=[item for item in cals if item["subject"]==std["file"]]
    ar=next(v for v in cal if v["kind"]=="ARC")
    fl=next(v for v in cal if v["kind"]=="FLAT")
    ref=next(v for v in refs if v["file"]=="f"+std["catalogName"]+".dat")
    wave_ref,flux_ref=np.loadtxt(verified(ref)).T
    if np.any(np.diff(wave_ref)<=0) or not np.isfinite(flux_ref).all() or np.any(flux_ref<=0):
        raise ValueError("Invalid standard reference spectrum")
    base=np.array(next(r["solution"]["quadratic"] for r in reversed(arcs) if r["centralAngstrom"]==10*std["centralNm"]))
    binning=int(std["binning"].split()[0])
    peaks=[]
    extracts=[]
    stations=[]
    with ExitStack() as stack:
        fits_std,fits_arc,fits_flat=[stack.enter_context(fits.open(verified(it),memmap=False)) for it in (std,ar,fl)]
        for amp,hdu in enumerate(fits_std[1:],1):
            if amp==5:
                continue
            h=hdu.header
            data,raw=image(hdu)
            a,_=image(fits_arc[amp])
            q,_=image(fits_flat[amp])
            if a.shape!=data.shape or q.shape!=data.shape:
                raise ValueError(f"ROI mismatch amp {amp}: arc {a.shape}, flat {q.shape}, standard {data.shape}")
            x=coord(h,binning,amp,data.shape[1])
            wave=np.polyval(base,x-origin)
            col=(np.arange(len(x))>=7)&(np.arange(len(x))<len(x)-7)
            expected=round(h["CRPIX2"]-1)
            mean=np.median(data[:,col],axis=1)
            region=np.arange(expected-30,expected+31)
            pos=int(region[np.argmax(mean[region])])
            if abs(pos-expected)==30:
                raise ValueError(f"Trace lies at search boundary amp {amp}")
            stations.append([amp,pos,expected,float(mean[pos])])
            profile=np.median(a[pos-5:pos+6],axis=0)
            sub=profile-median_filter(profile,size=31)
            indices,props=find_peaks(sub,prominence=max(45,.006*np.max(sub)),distance=2)
            for i,strength in zip(indices,props["prominences"]):
                if not col[i] or profile[i]>56000:
                    continue
                l,c,r=sub[i-1:i+2]
                shift=np.clip(.5*(l-r)/(l-2*c+r),-.5,.5) if l-2*c+r<0 else 0
                peaks.append((x[i]+shift*binning/2,float(strength)))
            response=q/np.maximum(gaussian_filter(q,sigma=(3,8),mode="nearest"),1)
            strip=np.arange(len(data))-pos
            core=abs(strip)<=max(3,round(16/binning))
            bg=(abs(strip)>=max(5,round(20/binning)))&(abs(strip)<=max(11,round(42/binning)))
            block=(wave>=6090)&(wave<=6690)&col
            normal=response[np.ix_(core|bg,block)]
            if normal.size and (np.min(normal)<.3 or np.max(normal)>2.5):
                raise ValueError(f"Invalid flat in aperture amp {amp}")
            values=data[:,block]/np.maximum(response[:,block],.2)
            counts=np.sum(values[core]-np.median(values[bg],axis=0),axis=0)
            saturated=np.max(raw[np.ix_(core,block)],axis=0)>=56000
            keep=~saturated&(counts>0)
            extracts.append((x[block][keep],counts[keep]*h["GAIN"]/std["exposureSeconds"]))
    model,lamp=fit_arc(peaks,base,std["centralNm"])
    x=np.concatenate([v[0] for v in extracts])
    counts=np.concatenate([v[1] for v in extracts])
    wave=np.polyval(model,x-origin)
    order=np.argsort(wave)
    wave=wave[order]
    counts=counts[order]
    pitch=abs(np.polyval(model,x-origin+binning/4)-np.polyval(model,x-origin-binning/4))[order]
    curves=[]
    for fwhm in [3.,5.,7.]:
        smooth=gaussian_filter1d(flux_ref,fwhm/(2.35482*.1))
        for ref_shift in (0.,-1.8):
            ref_sample=np.interp(wave,wave_ref+ref_shift,smooth)
            log=np.log(counts/(pitch*ref_sample))
            allowed=np.logical_or.reduce([(wave>=lo)&(wave<=hi) for lo,hi in windows])
            grouped=np.floor((wave-6090)/18).astype(int)
            bins=[]
            for g in np.unique(grouped[allowed]):
                keep=allowed&(grouped==g)
                if keep.sum()>=max(3,10//binning):
                    bins.append([float(np.median(wave[keep])),float(np.median(log[keep]))])
            centers,points=np.array(bins).T
            if len(points)<16:
                raise ValueError(f"{std['file']}: continuum {len(points)}, covered {wave.min()} to {wave.max()}, n={len(wave)}, trace centers={stations[:4]}, centers={centers.tolist()}")
            for degree in (1,2):
                u=(centers-6450)/300
                pars=np.polyfit(u,points,degree)
                resid=[]
                for i in range(len(points)):
                    j=np.arange(len(points))!=i
                    resid.append(float(points[i]-np.polyval(np.polyfit(u[j],points[j],degree),u[i])))
                curves.append({"fwhmAngstrom":fwhm,"referenceShiftAngstrom":ref_shift,"degree":degree,
                               "bins":bins,"logResponsePolynomial":pars.tolist(),
                               "leaveOneBinOutRelativeRms":float(np.sqrt(np.mean(np.expm1(resid)**2))),
                               "relativeAt6565":float(np.exp(np.polyval(pars,115/300)-np.polyval(pars,0))),
                               "relativeChange6535To6580":float(np.exp(np.polyval(pars,130/300)-np.polyval(pars,85/300))-1)})
    print(std["file"],stations[:4],len(lamp["matched"]),lamp["looRms"],
          [[round(v[k],5) for k in ("relativeAt6565","relativeChange6535To6580","leaveOneBinOutRelativeRms")] for v in curves],flush=True)
    return {"standard":std,"flat":fl,"arc":ar,"reference":ref,"arcFit":lamp,"traceCenters":stations,
            "wavesAirAngstrom":wave.tolist(),"electronsPerSecond":counts.tolist(),"curves":curves}

results=[solve(std) for std in standards]
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"scope":"Relative response only, separate lamp solutions and flat corrections; extinction and slit loss are present in the inferred curves",
               "airLineListSha256":sha(line_path),"normalizationPivotAngstrom":6450.,"continuumWindows":windows,
               "results":results},f,indent=2,sort_keys=True)
    f.write("\n")

