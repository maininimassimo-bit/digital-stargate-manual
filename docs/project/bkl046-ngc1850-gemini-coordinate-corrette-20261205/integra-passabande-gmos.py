"""Integrate STScI UVIS response over each diagnostic GMOS mosaic."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
import zipfile

root, runtime, out=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np


arc_file=root/"stima-mosaico-archi-gmos.json"
zip_file=root/"UVIS-STScI.zip"
arcs=json.loads(arc_file.read_bytes())["arcs"]

def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()

def integrate(wave, transmission, intervals):
    result=0.0
    for lower,upper in intervals:
        lo=max(wave[0], lower)
        hi=min(wave[-1], upper)
        if lo>=hi:
            continue
        x=np.r_[lo,wave[(wave>lo)&(wave<hi)],hi]
        result+=np.trapezoid(np.interp(x,wave,transmission),x)
    return float(result)

def nominal_vacuum_to_air(waves):
    sigma2=(1e4/waves)**2
    n=1+1e-8*(8342.13+2406030/(130-sigma2)+15997/(38.9-sigma2))
    return waves/n

filters=[]
with zipfile.ZipFile(zip_file) as archive:
    for chip in (1,2):
        for band in ("f656n","f673n"):
            entry=f"wfc3_uvis{chip}_{band}.txt"
            content=archive.read(entry)
            waves,throughput=np.loadtxt(BytesIO(content)).T
            if np.any(np.diff(waves)<=0) or not np.isfinite(throughput).all() or np.any(throughput<0):
                raise ValueError("Invalid throughput table")
            peak=int(throughput.argmax())
            core=throughput>=.01*throughput[peak]
            left=next((i+1 for i in range(peak-1,-1,-1) if not core[i]),0)
            right=next((i-1 for i in range(peak+1,len(core)) if not core[i]),len(core)-1)
            variants=[]
            for frame, w in [("table treated as air",waves),("table treated as vacuum then converted to air",nominal_vacuum_to_air(waves))]:
                core_interval=[float(w[left]),float(w[right])]
                total=integrate(w,throughput,[(0,float("inf"))])
                core_total=integrate(w,throughput,[core_interval])
                by_arc=[]
                for arc in arcs:
                    model=arc["solution"]
                    edges=[]
                    margin=[]
                    bracketed=[]
                    for c in model["chips"]:
                        lo,hi=c["edgePixels"]
                        spans=[(lo,hi)] if c["ccd"]!=2 else [(lo+256,hi)]
                        for a,b in spans:
                            a,b=a-model["origin"],b-model["origin"]
                            edges.append(sorted(np.polyval(model["quadratic"],[a,b])))
                            margin.append(sorted(np.polyval(model["quadratic"],[a+4,b-4])))
                            ids=[row[1] for row in c["identifiedLines"]]
                            reduced=[max(margin[-1][0],min(ids)),min(margin[-1][1],max(ids))]
                            bracketed.append(reduced)
                    def core_fraction(spans):
                        clipped=[(max(core_interval[0],a),min(core_interval[1],b)) for a,b in spans]
                        return integrate(w,throughput,clipped)/core_total
                    by_arc.append({"file":arc["file"],"centralNm":arc["centralAngstrom"]/10,
                                   "fullTableFractionDetector":integrate(w,throughput,edges)/total,
                                   "mainLobeFractionDetector":core_fraction(edges),
                                   "mainLobeFractionTrim4":core_fraction(margin),
                                   "mainLobeFractionTrim4AndWithinLampAnchors":core_fraction(bracketed)})
                variants.append({"wavelengthConvention":frame,"mainLobeOnePercentAngstromAir":core_interval,"arcs":by_arc})
            filters.append({"filter":band.upper(),"chip":chip,"memberSha256":hashlib.sha256(content).hexdigest(),
                            "archiveMember":entry,"variants":variants})
            print(entry,[(v["wavelengthConvention"],[(a["centralNm"],round(a["mainLobeFractionTrim4"],4),round(a["mainLobeFractionTrim4AndWithinLampAnchors"],4)) for a in v["arcs"]]) for v in variants])
report={"scope":"Geometric coverage weighted by reference throughput; no science extraction, spectrophotometric calibration or target identification",
        "throughputArchiveSha256":digest(zip_file),
        "throughputReference":"https://www.stsci.edu/hst/instrumentation/wfc3/performance/throughputs",
        "arcSolutionSha256":digest(arc_file),"filters":filters}
with out.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(report,f,indent=2,sort_keys=True)
    f.write("\n")

