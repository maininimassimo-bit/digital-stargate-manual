from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys
import warnings

root, packages=map(Path,sys.argv[1:])
sys.path.insert(0,str(packages))
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning,WCS
warnings.filterwarnings("ignore",category=FITSFixedWarning)

records=json.loads((root/"fits-manifest.json").read_bytes())
rows={}
timings=Counter()
grids={}
for item in records:
    filename=root/item["file"]
    with filename.open("rb") as file:
        if file_digest(file,"sha256").hexdigest()!=item["sha256"]:
            raise ValueError(f"{filename.name} digest mismatch")
    with fits.open(filename,memmap=False) as image:
        p=image[0].header
        if p["PROPOSID"]!=9560 or p["CCDGAIN"]!=2 or p["DETECTOR"]!="WFC" or "F555W" not in (p["FILTER1"],p["FILTER2"]):
            raise ValueError(f"{filename.name} tuple mismatch")
        if sum(h.header.get("EXTNAME")=="SCI" for h in image)!=1 or not p["SUBARRAY"]:
            raise ValueError(f"{filename.name} expected one subarray chip")
        h=image["SCI",1].header
        dq=image["DQ",1].data.astype(np.uint16,copy=False)
        if int(h["CCDCHIP"])!=1 or p["CCDAMP"]!="A":
            raise ValueError(f"{filename.name} detector mismatch")
        if image["SCI",1].data.shape!=dq.shape:
            raise ValueError(f"{filename.name} DQ geometry mismatch")
        w=WCS(h,fobj=image).deepcopy()
        size=(dq.shape[1],dq.shape[0])
        x,y=np.meshgrid((np.arange(100)+.5)*size[0]/100-.5,(np.arange(100)+.5)*size[1]/100-.5)
        grids[item["root"]]=(w,size,w.all_pix2world(np.column_stack([x.ravel(),y.ravel()]),0))
        timings[float(p["EXPTIME"])]+=1
        rows[item["root"]]={"chip":int(h["CCDCHIP"]),"dimensions":list(size),"ltv":[h.get("LTV1"),h.get("LTV2")],
                            "exposureSeconds":float(p["EXPTIME"]),"startMjd":float(p["EXPSTART"]),
                            "pixelsFlagged":{bit:int(np.count_nonzero(dq&bit)) for bit in (256,2048,4096)}}
if dict(timings)!={12.0:2,120.0:2}:
    raise ValueError(timings)
rates=[]
for a,(_,_,sky) in grids.items():
    for b,(w,(nx,ny),_) in grids.items():
        if a==b:
            continue
        x,y=w.all_world2pix(sky,0,quiet=True,maxiter=30,tolerance=1e-5).T
        rates.append({"from":a,"to":b,"detectorGridFraction":float(np.mean((x>=-.5)&(x<nx-.5)&(y>=-.5)&(y<ny-.5)))})
report={"inputs":records,"timings":dict(timings),"files":rows,"directionalCoverage":rates,
        "scope":"Subarray WCS grid and DQ counts. No source-level recovery or criterion closure tested.","scientificClosures":0}
(root/"wfc-screen.json").write_text(json.dumps(report,indent=2,sort_keys=True),encoding="utf-8")
print(json.dumps({"files":rows,"minOverlap":min(x["detectorGridFraction"] for x in rates)}))