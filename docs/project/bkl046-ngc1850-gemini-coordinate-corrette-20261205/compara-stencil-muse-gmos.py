"""Compare the narrow common spatial stencil on observed and projected spectra."""
import hashlib
import json
from pathlib import Path
import sys

root,runtime,out=map(Path,sys.argv[1:])
sys.path[:0]=[str(runtime),str(root.parent/"BKL046-F656N-NGC6440-pairability-20261204/runtime-scipy")]
import numpy as np
from scipy.ndimage import gaussian_filter1d

names=["gmos-fondo-comune.json","proiezione-muse-gmos-cote.json","confronto-halfa-gmos-muse.json"]
raw=[(root/file).read_bytes() for file in names]
observed,projection,frames=map(json.loads,raw)
air=np.arange(6511,6604.001,.25)
science={r["file"]:r for r in observed["results"] if r["source"]==617}
aligned={r["file"]:r["barycentricVelocityCorrectionKms"] for r in frames["results"] if r["instrument"]=="GMOS-S"}
window=((air>=6515)&(air<=6540))|((air>=6593)&(air<=6603))
stencils={"total":(6549,6584),"core":(6564,6572),"blue":(6549,6564),"red":(6572,6584)}

def index(wave,flux,width):
    if wave.min()>air.min() or wave.max()<air.max() or not np.isfinite(flux).all():
        raise ValueError("Spectrum does not cover the shared grid")
    data=np.interp(air,wave,flux)
    if width:
        data=gaussian_filter1d(data,width/.25)
    cont=np.polyval(np.polyfit(air[window]-6568,data[window],1),air-6568)
    if np.any(cont<=0):
        raise ValueError("Non-positive fitted continuum")
    line=1-data/cont
    return {k:float(np.trapezoid(line[(air>=a)&(air<=b)],air[(air>=a)&(air<=b)])) for k,(a,b) in stencils.items()}

target=next(r for r in projection["results"] if r["cube"]["epoch"]=="2021")
outcomes=[]
for blur in (0.,1.5,2.5):
    observed_metrics={}
    for file,r in science.items():
        spectrum=r["variants"][0]
        if spectrum["method"]!="bothClose":
            raise ValueError("Unexpected background stencil")
        wave=np.array(r["airWavelengthAngstrom"])*(1+aligned[file]/299792.458)
        observed_metrics[file]=index(wave,np.array(spectrum["normalizedProfile"]),blur)
    comparisons=[]
    for seeing in ("native","minus0.15","nominal","plus0.15"):
        refinements={}
        for leaf in target["projected"]:
            if leaf["file"] not in science or leaf["seeingScenario"]!=seeing:
                continue
            variant=leaf.get("methods",{}).get("bothClose",{})
            if variant.get("status")!="supported":
                continue
            refinements[leaf["file"]]=index(np.array(target["airWaveAngstrom"]),np.array(variant["projectedFlux"]),blur)
        if set(refinements)!=set(science):
            continue
        left,right=sorted(science)
        delta=lambda r:{key:r[right][key]-r[left][key] for key in stencils}
        comparisons.append({"seeing":seeing,"predicted":refinements,"predicted520Minus510Angstrom":delta(refinements),
                            "observed520Minus510Angstrom":delta(observed_metrics)})
    outcomes.append({"extraSpectralSigmaAngstrom":blur,"observed":observed_metrics,"comparisons":comparisons})

report={"scope":"Matched narrow stencil only, independent epochs; remaining edge and temporal limitations apply",
        "sha256Inputs":{k:hashlib.sha256(v).hexdigest() for k,v in zip(names,raw,strict=True)},"outcomes":outcomes}
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True)
    f.write("\n")
for item in outcomes:
    print(item["extraSpectralSigmaAngstrom"],[(r["seeing"],round(r["predicted520Minus510Angstrom"]["total"],4),
                                              round(r["observed520Minus510Angstrom"]["total"],4)) for r in item["comparisons"]])
