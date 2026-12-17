"""Audit the real IFU 24 sky pixtable and the spectral window retained for A826 work."""
from hashlib import file_digest
import json
from pathlib import Path
import sys

file,runtime,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io.fits import open as open_fits

with file.open("rb") as f:
    digest=file_digest(f,"sha256").hexdigest()
if digest!="179ca98ace4fca3159394d34ae84107335a2ef0b401541eb9b1835420587367f":
    raise ValueError("Unexpected product")
with open_fits(file,memmap=True) as f:
    names=("lambda","data","stat","dq")
    wave,flux,var,dq=(f[n].data.reshape(-1) for n in names)
    finite=(np.isfinite(wave)&np.isfinite(flux)&np.isfinite(var)&(var>=0))
    limits=(6563.73876953125,6574.98876953125)
    entries=[]
    for margin in (0.,1.875,3.125,8.):
        inside=(wave>=limits[0]-margin)&(wave<=limits[1]+margin)
        entries.append(dict(marginAngstrom=margin,insideRows=int(inside.sum()),
                            finiteRows=int((inside&finite).sum()),zeroDqRows=int((inside&finite&(dq==0)).sum())))
    values,counts=np.unique(dq,return_counts=True)
    quality={str(int(k)):int(v) for k,v in zip(values,counts,strict=True)}
    report=dict(productSha256=digest,phase="scibasic sky",coordinateFrame=str(f[0].header.get("ESO DRS MUSE PIXTABLE WCS","")),
                totalRows=wave.size,finiteWithNonnegativeVariance=int(finite.sum()),dqValueCounts=quality,coreLimitsAngstrom=limits,windows=entries)
with out.open("x",encoding="utf-8") as f:
    json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
print(json.dumps(report,sort_keys=True))
