"""Retrieve the individual reduced exposures named in archived A826."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

root, work, runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits
import numpy as np
from io import BytesIO

parent=root/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"ADP.2016-07-14T14-17-17.826.fits"
h=fits.getheader(parent)
labels=[(h[f"DCARC{i}"],h[f"PROV{i}"].removesuffix(".fits"),h[f"DCORG{i}"]) for i in range(1,5)]
if any(not label.startswith("S.MUSE.") or expected not in name for label,expected,name in labels):
    raise ValueError("Unexpected parent association")
dest=work/"cubi-singoli"
dest.mkdir(exist_ok=True)

def acquire(record):
    label,expected,original=record
    url="https://dataportal.eso.org/dataPortal/soda/sync?"+urlencode(
        dict(ID="ivo://eso.org/ID?"+label,POS="CIRCLE 84.64284925734249 -69.10196717518609 0.003",
             BAND="6.535e-7 6.61e-7"))
    with urlopen(url,timeout=60) as response:
        payload=response.read(12_000_001)
    if len(payload)>12_000_000 or len(payload)%2880 or not payload.startswith(b"SIMPLE  ="):
        raise ValueError("Incomplete individual cube")
    name=label.replace(":","-")+".fits"
    if (dest/name).exists():
        with fits.open(dest/name,memmap=False) as archived, fits.open(BytesIO(payload),memmap=False) as remote:
            for tag in ("DATA","STAT"):
                a,b=archived[tag],remote[tag]
                keys=("NAXIS1","NAXIS2","NAXIS3","CRVAL1","CRVAL2","CRVAL3","CRPIX1","CRPIX2","CRPIX3","CTYPE3","CD3_3")
                if any(a.header.get(k)!=b.header.get(k) for k in keys) or not np.array_equal(a.data,b.data,equal_nan=True):
                    raise ValueError("Existing archived individual cube differs in science or coordinates")
            if any(archived[0].header[k]!=remote[0].header[k] for k in ("ARCFILE","PROV1","ORIGFILE")):
                raise ValueError("Existing archived individual cube differs in identity")
        payload=(dest/name).read_bytes()
    else:
        with (dest/name).open("xb") as f:
            f.write(payload)
    hh=fits.getheader(dest/name)
    if hh["INSTRUME"]!="MUSE" or hh["PROV1"].removesuffix(".fits")!=expected or hh["ARCFILE"].removesuffix(".fits")!=label or hh["ORIGFILE"]!=original or hh["EXPTIME"]<=0:
        raise ValueError("Individual cube does not match raw exposure")
    return dict(id=label,name=name,expectedRaw=expected,originalCubeName=original,request=url,
                seconds=hh["EXPTIME"],bytes=len(payload),sha256=sha256(payload).hexdigest())
with ThreadPoolExecutor(max_workers=2) as pool:
    records=list(pool.map(acquire,labels))
with (dest/"acquisizione.json").open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(records,indent=2,sort_keys=True),file=f)


