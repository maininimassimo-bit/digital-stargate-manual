"""Estimate relative UVIS F656N depression using only fully covered main lobes."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import zipfile

root,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np

def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()

profile=root/"profilo-halfa-gmos.json"
uv=root/"UVIS-STScI.zip"
results=json.loads(profile.read_bytes())["exposures"]
filters=[]
with zipfile.ZipFile(uv) as archive:
    for chip in (1,2):
        member=f"wfc3_uvis{chip}_f656n.txt"
        w,t=np.loadtxt(BytesIO(archive.read(member))).T
        im=int(np.argmax(t))
        above=t>=.01*t[im]
        lo=int(np.flatnonzero(~above[:im])[-1])+1
        hi=im+int(np.flatnonzero(~above[im:])[0])
        filters.append((member,w[lo:hi],t[lo:hi]))

report=[]
for exposure in results:
    waves=np.array(exposure["airWavelengthAngstrom"])
    variants=[]
    for trace in exposure["variants"]:
        if trace["normalizedContinuum"] is None:
            continue
        flux=np.array(trace["normalizedContinuum"],dtype=float)
        for member,x,t in filters:
            for delta in [-2.,-1.,0.,1.]:
                # Bound sensitivity to either wavelength convention and sub-Angstrom arc drift.
                points=x+delta
                mask=(waves>=points.min()-1.25)&(waves<=points.max()+1.25)
                if (waves[0]>points.min() or waves[-1]<points.max() or
                    not np.isfinite(flux[mask]).all() or np.max(np.diff(waves[mask]))>1.25):
                    raise ValueError(f"{exposure['file']}: unsupported band integration")
                relative=np.interp(points,waves,flux)
                weight=points*t
                ratio=float(np.trapezoid(relative*weight,points)/np.trapezoid(weight,points))
                if ratio<=0:
                    raise ValueError("Nonpositive weighted flux")
                variants.append({"method":trace["method"],"band":member,
                                 "airShiftOfTableAngstrom":delta,"relativeBandFlux":ratio,
                                 "suppressionMag":float(-2.5*np.log10(ratio))})
    offsets=[r["suppressionMag"] for r in variants]
    report.append({"file":exposure["file"],"source":exposure["catalogSource"],"measurements":variants,
                   "modelSpanMag":[min(offsets),max(offsets)]})
    print(exposure["file"],[round(min(offsets),5),round(max(offsets),5)],flush=True)

with out.open("x",encoding="utf-8",newline="\n") as file:
    json.dump({"scope":"Relative band suppression with fitted local continuum, uncalibrated instrumental counts and no stellar deblending",
               "coverage":"Main lobe at 1 percent of passband peak; two chips and -2 to +1 Angstrom table shifts",
               "profileSha256":sha(profile),"throughputZipSha256":sha(uv),"exposures":report},file,indent=2,sort_keys=True)
    file.write("\n")
