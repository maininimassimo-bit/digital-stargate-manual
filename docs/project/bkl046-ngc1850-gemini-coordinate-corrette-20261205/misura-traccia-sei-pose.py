"""Compare the overscan-corrected continuum around fixed spatial rows in six poses."""
import hashlib
import json
from pathlib import Path
import re
import sys
import warnings

root, runtime, out = map(Path, sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS

warnings.filterwarnings("ignore",category=FITSFixedWarning,message=".*RADECSYS.*")
target=SkyCoord(77.168554053,-68.765457977,unit="deg")
records=sum([json.loads((root/name).read_bytes()) for name in ("grezzi-gemini.json","grezzi-gemini-dither.json")],[])
positions={row["file"]:row for row in json.loads((root/"fenditura-gemini.json").read_bytes())["observations"]}

def columns(value):
    a,b,_,_=map(int,re.findall(r"\d+",value))
    return slice(a-1,b)

rows=np.arange(793,876)
def background_correct(profile):
    left=profile[(rows>=798)&(rows<=807)]
    right=profile[(rows>=855)&(rows<=864)]
    return profile-np.interp(rows,[802.5,859.5],[np.median(left),np.median(right)])

output=[]
for rec in sorted(records,key=lambda item:item["file"]):
    path=root/rec["file"]
    with path.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=rec["sha256"]:
            raise ValueError(f"Digest mismatch: {path.name}")
    pos=positions[path.stem]
    amps=[]
    with fits.open(path,memmap=False) as ff:
        if ff[0].header["DATALAB"]!=rec["dataset"] or len(ff)!=13:
            raise ValueError(f"Unexpected exposure: {path.name}")
        for amp,hdu in enumerate(ff[1:],1):
            if amp==5:
                continue
            h=hdu.header
            _,nominal=WCS(h,naxis=2).world_to_pixel(target)
            data=np.asarray(hdu.data[rows,columns(h["DATASEC"])],dtype=float)
            bias=np.median(hdu.data[rows,columns(h["BIASSEC"])],axis=1)
            corrected=data[:,12:-12]-bias[:,None]
            profile=background_correct(np.median(corrected,axis=1))
            window=np.abs(rows-840)<=5
            near=np.abs(rows-float(nominal))<=5
            peak=int(rows[window][profile[window].argmax()])
            amps.append({"amplifier":amp,"wcsNominalRow":float(nominal),
                         "candidateRowPeak":peak,"candidateApertureMedianAdu":float(np.median(profile[window])),
                         "nominalApertureMedianAdu":float(np.median(profile[near])),
                         "profileAdu":profile.tolist()})
    candidate=float(np.median([amp["candidateApertureMedianAdu"] for amp in amps]))
    nominal=float(np.median([amp["nominalApertureMedianAdu"] for amp in amps]))
    output.append({"file":path.name,"sha256":rec["sha256"],"crossSlitArcsec":pos["nominalCrossSlitArcsec"],
                   "centwaveNm":pos["gratingCentralNm"],"candidateMedianAdu":candidate,"nominalMedianAdu":nominal,
                   "amplifiers":amps})
    print(path.name,round(pos["nominalCrossSlitArcsec"],3),round(candidate,3),round(nominal,3),flush=True)

with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"exposures":output,"absoluteTraceIdentification":False,"profileRowsZeroBased":rows.tolist(),
               "scope":"Overscan-corrected continuum contrast, same grating setting comparisons in raw detector coordinates; model and source identity require separate validation."},
              f,indent=2,sort_keys=True)
    f.write("\n")
