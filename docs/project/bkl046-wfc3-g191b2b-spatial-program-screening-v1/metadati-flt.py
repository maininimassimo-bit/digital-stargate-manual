from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode

root, deps, result = map(Path, sys.argv[1:4])
mode = sys.argv[4]
if mode not in ("online","offline"):
    raise ValueError("Unknown mode")
sys.path.insert(0,str(root))
sys.path.insert(0,str(deps))
from acquisisci import fetch, save
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np
from misura import measure, verified, PIN
import warnings
from io import BytesIO
import astropy

ASSOCIATIONS = ("ibwh01020","ibwh01030","ibwh01040")
IDENTITY = ("ROOTNAME","PROPOSID","TARGNAME","FILTER")
KEYS = ("APERTURE","SUBARRAY","CCDAMP","PCTETAB","PCTECORR","FLUXCORR","SCAN_TYP","CAL_VER","EXPFLAG")

if astropy.__version__ != "7.2.0":
    raise ValueError("Astropy runtime differs")
warnings.filterwarnings("ignore", category=FITSFixedWarning)
protocol = json.loads(verified(root/"protocollo.json",PIN))
pam = fits.getdata(BytesIO(verified(root/"UVIS1wfc3_map.fits", protocol["pam"]["1"])))
record = []
for obs, band in zip(ASSOCIATIONS, ("F438W","F606W","F814W"),strict=True):
    response = (root/"source"/f"{obs}-products.json").read_bytes()
    payload = json.loads(response)
    if payload["status"] != "COMPLETE":
        raise ValueError(f"Incomplete response: {obs}")
    candidates = [r for r in payload["data"] if r["project"]=="CALWF3" and r["dataRights"]=="PUBLIC"
                  and r["productType"]=="SCIENCE" and r["filters"]==band and r["productSubGroupDescription"]=="FLT"]
    if len(candidates)!=2:
        raise ValueError(f"Unexpected number of FLTs: {obs}")
    for item in sorted(candidates,key=lambda r:r["productFilename"]):
        leaf = item["productFilename"]
        if leaf[:6] != obs[:6] or not leaf.endswith("_flt.fits") or len(leaf)!=18 or item["dataURI"]!="mast:HST/product/"+leaf:
            raise ValueError(f"Product identity: {leaf}")
        path = root/"source"/leaf
        if not path.exists() and mode=="online":
            data = fetch("https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":item["dataURI"]}),100663296)
            if not data.startswith(b"SIMPLE  =") or len(data)%2880:
                raise ValueError("Incomplete FITS container")
            save(path,data)
        with fits.open(path,memmap=False) as image:
            header = image[0].header.copy()
            science = [{k:h.header.get(k) for k in ("CCDCHIP","BINAXIS1","BINAXIS2","NAXIS1","NAXIS2")}
                       for h in image if h.name=="SCI"]
            sci, = [h for h in image if h.name=="SCI"]
            sh = sci.header
            if any(sh[k]!=1 for k in ("CCDCHIP","BINAXIS1","BINAXIS2")):
                raise ValueError("Unexpected diagnostic detector")
            measurement = dict(exptimeSeconds=header["EXPTIME"],fluxCalibratedRadii={})
            seed = np.array(WCS(sh,image).celestial.world_to_pixel_values(header["RA_TARG"],header["DEC_TARG"]))
            height,width = sci.shape
            if not np.isfinite(seed).all() or not (28 <= seed[0] < width-28 and 28 <= seed[1] < height-28):
                status = "TARGET_CHIP_UNRESOLVED"
            else:
                error,dq = (image[k,sh["EXTVER"]].data for k in ("ERR","DQ"))
                status = measure(np,sci.data.astype(float),error.astype(float),dq,pam,seed,sh,protocol,measurement)
            measurement["state"] = status
        observed = tuple(header[k] for k in IDENTITY)
        if observed[0].lower()!=leaf.removesuffix("_flt.fits") or observed[1]!=12707 or observed[3]!=band or observed[2].replace("-","")!="G191B2B":
            raise ValueError(f"Header identity differs: {leaf}: {observed}")
        record.append(dict(association=obs,sourceResponseSha256=sha256(response).hexdigest(),file=leaf,
                           sha256=sha256(path.read_bytes()).hexdigest(),band=band,header={k:header.get(k) for k in KEYS},scienceHeaders=science,diagnosticPhotometry=measurement))
summary=dict(selection="First fixed three-band association block in visit ibwh01, all corresponding public CALWF3 FLTs.",
             files=record,scientificClosures=0,nativeExecutions=0)
encoded=(json.dumps(summary,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
save(result,encoded)
print(json.dumps([r["header"] for r in record],sort_keys=True))



