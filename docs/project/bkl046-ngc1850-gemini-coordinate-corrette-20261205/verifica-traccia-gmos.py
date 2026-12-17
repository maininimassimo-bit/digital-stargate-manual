"""Measure the dominant raw spatial trace without assigning it to Gaia 617."""
import csv
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import statistics
import sys
import warnings

root,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS

warnings.filterwarnings("ignore",category=FITSFixedWarning,message=".*RADECSYS.*")
target=SkyCoord(77.168554053,-68.765457977,unit="deg")
records=json.loads((root/"grezzi-gemini.json").read_bytes())
catalog=root.parent/"BKL046-SPCC-NGC1850-MUSE-cromatico-v693/catalogo-kamann.tsv"
raw=catalog.read_bytes()
catalog_sha=sha256(raw).hexdigest()
if catalog_sha!="9b99a6e835dc3a09b3caac0ac508c920045d3976f1318a70ca54d90cdf5c56c4":
    raise ValueError("Unexpected local HST photometry catalogue")
text=[line for line in raw.decode().splitlines() if line and not line.startswith("#")]
neighbors=[]
for row in csv.DictReader(text,delimiter="\t"):
    if not row["Id"].strip().isdigit():
        continue
    star=SkyCoord(float(row["RAJ2000"]),float(row["DEJ2000"]),unit="deg",frame="fk5").icrs
    mag=float(row["F438w"]) if row["F438w"].strip() else None
    neighbors.append((row["Id"].strip(),star,mag))
if not any(id=="617" for id,_,_ in neighbors):
    raise ValueError("Target missing from HST catalogue")

def section(value):
    numbers=tuple(map(int,re.findall(r"\d+",value)))
    if len(numbers)!=4 or not (1<=numbers[0]<=numbers[1] and 1<=numbers[2]<=numbers[3]):
        raise ValueError(f"Unexpected detector section {value}")
    x0,x1,y0,y1=numbers
    return slice(y0-1,y1),slice(x0-1,x1)

report=[]
for record in records:
    path=root/record["file"]
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=record["sha256"]:
            raise ValueError("Raw FITS differs")
    profiles=[]
    with fits.open(path,memmap=False) as ff:
        if ff[0].header["DATALAB"]!=record["dataset"]:
            raise ValueError("Raw identity differs")
        for i,hdu in enumerate(ff[1:],1):
            h=hdu.header
            wcs=WCS(h,naxis=2)
            _, row=wcs.world_to_pixel(target)
            nearest=int(np.rint(row))
            yy,xx=section(h["DATASEC"])
            by,bx=section(h["BIASSEC"])
            if yy!=by or yy.start!=0 or not 40<=nearest<yy.stop-40:
                raise ValueError("The target falls outside the test window")
            select=slice(nearest-40,nearest+41)
            counts=np.asarray(hdu.data[select,xx],dtype=float)
            bias=np.median(hdu.data[select,bx],axis=1)
            corrected=counts-bias[:,None]
            profile=np.median(corrected-np.median(corrected,axis=0),axis=1)
            index=int(np.argmax(profile[15:-15])+15)
            peak=index+select.start
            profiles.append({
                "amplifier":i,"nominalTargetRowZeroBased":float(row),"strongestTraceRowZeroBased":peak,
                "peakMedianAboveLocalBackgroundAdu":float(profile[index]),
                "nominalTargetMedianAboveLocalBackgroundAdu":float(profile[40]),
                "rowDifference":float(peak-row),
            })
        wcs=WCS(ff[1].header,naxis=2)
        refx=ff[1].header["CRPIX1"]-1
        cd=wcs.pixel_scale_matrix
        sx=3600*float(np.hypot(*cd[:,0]))
        candidates=[]
        for id,star,mag in neighbors:
            xx, yy=wcs.world_to_pixel(star)
            if abs((xx-refx)*sx)<=1.0 and abs(yy-profiles[0]["strongestTraceRowZeroBased"])<=4:
                candidates.append({"id":id,"nominalRowZeroBased":float(yy),"nominalCrossSlitArcsec":float((xx-refx)*sx),
                                   "F438w":mag})
        ranked=sorted(candidates,key=lambda x:(x["F438w"] is None,x["F438w"] or 0))
    bright=[p for p in profiles if p["peakMedianAboveLocalBackgroundAdu"]>=12 and p["amplifier"]!=5]
    if len(bright)<7:
        raise ValueError("A reproducible useful diagnostic trace is absent")
    report.append({"dataset":record["dataset"],"file":path.name,"profiles":profiles,
                   "repeatableBrightAmplifierCount":len(bright),
                   "medianRawRowDifference":statistics.median(p["rowDifference"] for p in bright),
                   "catalogCandidatesNearNominalBrightTrace":ranked})
result={"scope":"raw, overscan-corrected spatial profile near the nominal Gaia position",
        "catalogSha256":catalog_sha,"targetGaiaId":"4661271076597871488",
        "exposures":report,"astrometricTraceIdentityVerified":False,
        "wavelengthCalibrationVerified":False,"independentRedSpectrumOfTargetVerified":False}
with out.open("x",encoding="utf-8",newline="\n") as file:
    json.dump(result,file,sort_keys=True,indent=2)
    file.write("\n")