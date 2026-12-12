"""Fit independent air wavelength solutions to the three GMOS-S CCDs."""
import hashlib
import json
from pathlib import Path
import re
import sys

root, output = map(Path, sys.argv[1:])
sys.path[:0] = [r"O:\BKL046-ACS-WFC-runtime-7.2.0", str(root.parent / "BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy")]
import numpy as np
from astropy.io import fits
from scipy.ndimage import median_filter
from scipy.signal import find_peaks

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def section(value):
    a,b,c,d = map(int,re.findall(r"\d+",value))
    return slice(c-1,d), slice(a-1,b)

line_file = root / "CuAr_GMOS.dat"
lines = np.sort([float(row.split()[0]) for row in line_file.read_text().splitlines() if row.strip() and not row.lstrip().startswith("#")])
gaps = [0,32.25,63.65]
midpoint = 1567.5

def nearest(values):
    indexes = lines.searchsorted(values).clip(1,len(lines)-1)
    choose_left = abs(values-lines[indexes-1]) < abs(values-lines[indexes])
    return lines[indexes-choose_left.astype(int)]

def fit_arc(peaks, central):
    """Use the repeatable four-arc pattern to seed a smooth mosaic solution."""
    origin = 1567.5
    x = np.array([pixel-origin for group in peaks for pixel,_ in group])
    intensity = np.array([prom for group in peaks for _,prom in group])
    model = np.array([0.000008,-1.0035,central-5.5])
    for tolerance, minimum in [(2.4,110),(1.6,88),(1.15,65),(.95,65)]:
        predicted = np.polyval(model,x)
        matched = nearest(predicted)
        eligible = np.flatnonzero((abs(predicted-matched)<tolerance) & (intensity >= minimum))
        chosen = {}
        for i in eligible:
            old=chosen.get(matched[i])
            if old is None or abs(predicted[i]-matched[i]) < abs(predicted[old]-matched[old]):
                chosen[matched[i]]=i
        indices=np.array(sorted(chosen.values()))
        if len(indices)<20 or np.ptp(x[indices])<2100:
            raise ValueError(f"Too few secure matches at {central}: {len(indices)}")
        model = np.polyfit(x[indices],matched[indices],2)
    checks=[]
    for i in indices:
        rest=indices[indices!=i]
        loo=np.polyfit(x[rest],matched[rest],2)
        checks.append(float(matched[i]-np.polyval(loo,x[i])))
    boundaries = []
    for chip,gap in enumerate(gaps):
        lo=1024*chip+gap-.5
        hi=lo+1024
        selected=indices[(x[indices]+origin>=lo)&(x[indices]+origin<hi)]
        boundaries.append({"ccd":chip+1, "edgePixels":[lo,hi],
                           "edgeModelAngstromAir":np.polyval(model,[lo-origin,hi-origin]).tolist(),
                           "identifiedLines":[[float(x[i]+origin),float(matched[i]),float(intensity[i])] for i in selected]})
    return {"origin":origin,"quadratic":model.tolist(),"leaveOneOutRmsAngstrom":float(np.sqrt(np.mean(np.square(checks)))),
            "leaveOneOutMaxAbsAngstrom":float(max(map(abs,checks))),"chips":boundaries}

results = []
for number in (69,71,93,95):
    path = root / f"S20241228S{number:04d}.fits"
    groups = [[] for _ in gaps]
    with fits.open(path,memmap=False) as ff:
        primary = ff[0].header
        central = float(primary["CENTWAVE"])*10
        if len(ff)!=13 or primary["OBSTYPE"]!="ARC":
            raise ValueError(path.name)
        for amp,hdu in enumerate(ff[1:],1):
            if amp==5:
                continue
            h=hdu.header
            chip=(amp-1)//4
            _,xx=section(h["DATASEC"])
            _,bx=section(h["BIASSEC"])
            x0,x1,_,_=map(int,re.findall(r"\d+",h["DETSEC"]))
            rows=slice(830,851)
            if x1-x0+1!=512 or xx.stop-xx.start!=256:
                raise ValueError(h["DETSEC"])
            counts=np.asarray(hdu.data[rows,xx],dtype=float)
            bias=np.median(hdu.data[rows,bx],axis=1)
            profile=np.median(counts-bias[:,None],axis=0)
            signal=profile-median_filter(profile,size=47)
            indexes, properties=find_peaks(signal,prominence=45,distance=3)
            for i,prom in zip(indexes,properties["prominences"]):
                if not 6 <= i < len(signal)-6 or profile[i]>56000:
                    continue
                a,b,c=signal[i-1:i+2]
                shift=np.clip(.5*(a-c)/(a-2*b+c),-.5,.5) if a-2*b+c < 0 else 0
                groups[chip].append(((x0-1)/2+gaps[chip]+i+shift,float(prom)))
        solution=fit_arc(groups,central)
    results.append({"file":path.name,"sha256":digest(path),"centralAngstrom":central,"solution":solution})
    print(path.name,solution["quadratic"],[(len(chip["identifiedLines"]),chip["edgeModelAngstromAir"]) for chip in solution["chips"]],flush=True)

with output.open("x", encoding="utf-8", newline="\n") as f:
    json.dump({"lineListSha256":digest(line_file),"arcs":results,"units":"angstrom air","rowRangeZeroBased":[830,850],
               "excludedAmplifier":5,"scope":"diagnostic mosaic fit; identifications are provisional; no target identification or flux calibration"},
              f,indent=2,sort_keys=True)
    f.write("\n")


