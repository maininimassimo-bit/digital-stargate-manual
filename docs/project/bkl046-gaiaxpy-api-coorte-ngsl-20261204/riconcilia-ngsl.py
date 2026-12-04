"""Confirm the current-release integrated uncertainties against the archived NGSL study."""
from hashlib import sha256
from pathlib import Path
import json
import sys

out,deps,prior=map(Path,sys.argv[1:])
sys.path.insert(0,str(deps))
import numpy as np

raw=prior.read_bytes()
pin="34776fa36a9c408a4ec4f6d583e4bbe1de4bbe8ec93a25449dcb0a6d723380aa"
if sha256(raw).hexdigest()!=pin:
    raise ValueError("Archived NGSL comparison differs")
prior_rows={row["sourceId"]:row for row in json.loads(raw)["targets"]}
report=json.loads((out/"riscontro.json").read_bytes())
array_path=out/"2.2.0"/"arrays.npz"
maximum=0.
checked=0
with np.load(array_path,allow_pickle=False) as pack:
    for row,wave,flux,error,packed in zip(report["rows"],pack["wave"],pack["flux"],
                                         pack["error"],pack["correlation"],strict=True):
        archived=prior_rows[row["sourceId"]]
        for old,new in zip(archived["bins"],row["bandVariance"],strict=True):
            if old["bandNm"]!=new["bandNm"]:
                raise ValueError("Mismatched spectral interval")
            lo,hi=old["bandNm"]
            basis=np.empty(len(wave))
            clipped=np.r_[lo,wave[(wave>lo)&(wave<hi)],hi]
            for i,vector in enumerate(np.eye(len(wave))):
                basis[i]=np.trapezoid(np.interp(clipped,wave,vector),clipped)
            scaled=basis*error
            ij=np.tril_indices(len(wave),k=-1)
            variance=float(np.dot(scaled,scaled)+2*np.dot(packed,scaled[ij[0]]*scaled[ij[1]]))
            sigma=float(variance**.5/np.dot(basis,flux))
            maximum=max(maximum,abs(sigma/old["gaiaFormalFullSigmaFraction"]-1))
            checked+=1
if checked!=54 or maximum>2e-12:
    raise ValueError("The archived current-release uncertainty differs")
receipt=dict(schema="BKL046_GAIAXPY_NGSL_FORMAL_SIGMA_READBACK_V1",archiveSha256=pin,
             checkedSourceBands=checked,maximumRelativeSigmaDifference=maximum,
             inputArraysSha256=sha256(array_path.read_bytes()).hexdigest())
with (out/"riscontro-rilettura-v575.json").open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(receipt,indent=2,sort_keys=True),file=out)
print(json.dumps(receipt))