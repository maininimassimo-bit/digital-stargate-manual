"""Propagate the relative standard-star response through the UVIS F656N diagnostic."""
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
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

paths={key:root/name for key,name in {"response":"risposta-standard-gmos.json",
    "gmos":"profilo-halfa-gmos.json","noResponse":"depressione-f656n-gmos.json",
    "uv":"UVIS-STScI.zip"}.items()}
response=json.loads(paths["response"].read_bytes())["results"]
gmos=json.loads(paths["gmos"].read_bytes())["exposures"]
priors=json.loads(paths["noResponse"].read_bytes())["exposures"]
filters={}
with zipfile.ZipFile(paths["uv"]) as archive:
    for chip in (1,2):
        member=f"wfc3_uvis{chip}_f656n.txt"
        w,t=np.loadtxt(BytesIO(archive.read(member))).T
        im=int(np.argmax(t))
        above=t>=.01*t[im]
        lo=int(np.flatnonzero(~above[:im])[-1])+1
        hi=im+int(np.flatnonzero(~above[im:])[0])
        filters[member]=w[lo:hi],t[lo:hi]

results=[]
for rec,prior in zip(gmos,priors,strict=True):
    if rec["file"]!=prior["file"]:
        raise ValueError("Inconsistent exposure order")
    chosen=next(s for s in response if s["standard"]["centralNm"]==rec["centralNm"])
    wave=np.array(rec["airWavelengthAngstrom"])
    mask=((wave>=6515)&(wave<=6540))|((wave>=6593)&(wave<=6603))
    prior_join={(r["method"],r["band"],r["airShiftOfTableAngstrom"]):r["suppressionMag"] for r in prior["measurements"]}
    measures=[]
    for variant in rec["variants"]:
        if variant["normalizedContinuum"] is None:
            continue
        counts=np.array(variant["counts"],dtype=float)
        prior_shape=np.array(variant["normalizedContinuum"],dtype=float)
        u=(wave-6450)/300
        for i,curve in enumerate(chosen["curves"]):
            relative_response=np.exp(np.polyval(curve["logResponsePolynomial"],u)-curve["logResponsePolynomial"][-1])
            corrected=counts/relative_response
            continuum=np.polyval(np.polyfit(wave[mask]-6568,corrected[mask],1),wave-6568)
            shape=corrected/continuum
            for (method,band,delta),baseline in prior_join.items():
                if method!=variant["method"]:
                    continue
                x,t=filters[band]
                coords=x+delta
                weights=coords*t
                ratio=lambda values: float(np.trapezoid(np.interp(coords,wave,values)*weights,coords)/np.trapezoid(weights,coords))
                initial=-2.5*np.log10(ratio(prior_shape))
                if not np.isclose(initial,baseline,atol=1e-10,rtol=0):
                    raise ValueError("Cannot reproduce the prior filter integral")
                final=-2.5*np.log10(ratio(shape))
                measures.append({"method":method,"band":band,"airShift":delta,"curveIndex":i,
                                 "depressionMag":float(final),"changeFromUncorrectedMag":float(final-baseline)})
    r={"file":rec["file"],"standard":chosen["standard"]["catalogName"],"measurements":measures}
    for key in ("depressionMag","changeFromUncorrectedMag"):
        values=[a[key] for a in measures]
        r[key+"Span"]=[min(values),max(values)]
    results.append(r)
    print(rec["file"],r["depressionMagSpan"],r["changeFromUncorrectedMagSpan"],flush=True)

with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump({"scope":"Relative response transfer sensitivity with continuum re-estimated on each trial; not absolute spectrophotometry",
               "inputs":{key:sha(path) for key,path in paths.items()},"exposures":results},f,indent=2,sort_keys=True)
    f.write("\n")
