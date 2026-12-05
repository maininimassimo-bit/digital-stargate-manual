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

gaps = [0,32.25,63.65]
arcs = {}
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
        arcs[number] = groups

results = []
for low,high in [(71,69),(95,93)]:
    chips=[]
    for chip in range(3):
        a,b = [np.array(arcs[num][chip]) for num in (low,high)]
        a = a[a[:,1]>250]
        b = b[b[:,1]>250]
        matches=[]
        for x,pa in a:
            offsets=b[:,0]-x
            plausible=np.where((offsets>=88)&(offsets<=112)&(b[:,1]/pa>0.45)&(b[:,1]/pa<2.2))[0]
            if len(plausible)==1:
                matches.append((float(x),float(b[plausible[0],0]),float(offsets[plausible[0]])))
        offsets=np.array([row[2] for row in matches])
        med=np.median(offsets)
        stable=[row for row in matches if abs(row[2]-med)<3]
        if len(stable)<4:
            raise ValueError(f"Too few matching features for {low}/{high} CCD {chip+1}")
        chips.append({"ccd":chip+1,"matchedFeatures":stable,"medianShiftBinnedPixels":float(np.median([row[2] for row in stable]))})
    results.append({"pair":[f"S20241228S{num:04d}.fits" for num in (low,high)],
                    "pairSHA256":[digest(root/f"S20241228S{num:04d}.fits") for num in (low,high)],"chips":chips})
report={"scope":"Repeatability and relative feature displacement for the two central settings. The 100 angstrom setting step is nominal.", "absoluteCalibrationVerified":False, "pairs":results}
with output.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True)
    f.write("\n")
for item in results:
    print(item["pair"],[(len(c["matchedFeatures"]),round(c["medianShiftBinnedPixels"],3)) for c in item["chips"]])
