"""Measure sensitivity of the NGC 1850 GMOS H-alpha index to six background rows."""
from ast import FunctionDef, parse
from hashlib import file_digest
import json
from pathlib import Path
import sys

project, work, runtime, output = map(Path, sys.argv[1:])
PLAN = "7aca64bde8a042e9c0236bab4c4559b69a632b7a60461e0ed9c88b1ba34e3c11"


def pinned(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=expected:
            raise ValueError(f"Hash differs for {path.name}")
    return path


def replace_once(text, old, new):
    if text.count(old)!=1:
        raise ValueError(f"Expected one code anchor: {old}")
    return text.replace(old,new,1)


plan=json.loads(pinned(work/"protocollo.json",PLAN).read_bytes())
root=project/"BKL046-NGC1850-Gemini-coordinate-corrette-20261205"
source=pinned(root/"misura-fondo-spaziale-halfa.py",plan["extractorSha256"])
previous=json.loads(pinned(root/"gmos-fondo-comune.json",plan["priorStencilSha256"]).read_bytes())
prior_compare=json.loads(pinned(root/"stencil-comune-muse-gmos.json",plan["priorComparisonSha256"]).read_bytes())
bary=json.loads(pinned(root/"confronto-halfa-gmos-muse.json",plan["barycentricInputsSha256"]).read_bytes())
modes=[("all",[])]+[(f"omit_{value:+.2f}",[value]) for value in plan["skyRowsArcsec"]]
modes += [(f"omit_symmetric_{value:.2f}",[-value,value]) for value in plan["skyRowsArcsec"] if value>0]
code=source.read_text(encoding="utf-8")
start=code.index('    modes=[("left",')
finish=code.index("    variants=[]",start)
code=code[:start]+"    modes=frozen_modes\n"+code[finish:]
code=replace_once(code,'    for label,(lo,hi),degree in modes:','    for label,omissions in modes:')
code=replace_once(code,
    '        include=((y>=lo)&(y<=hi)) if label in ("left","right") else ((abs(y)>=lo)&(abs(y)<=hi))',
    '''        include=np.isin(np.round(y,2),frozen_rows)
        if int(include.sum())!=6:
            raise ValueError("Frozen narrow stencil does not resolve six rows")
        include &= ~np.isin(np.round(y,2),omissions)
        if min(np.count_nonzero(include & (y<0)),np.count_nonzero(include & (y>0)))<2:
            raise ValueError("Too few rows on one side of the trace")
        degree=1''')
end=code.index("\nresults=[]")
globals_={"__name__":"background_rows","__file__":str(source),"frozen_modes":modes,"frozen_rows":plan["skyRowsArcsec"]}
old=sys.argv
try:
    sys.argv=[str(source),str(root),str(runtime),str(output)]
    exec(compile(code[:end],str(source),"exec"),globals_)
finally:
    sys.argv=old
np=globals_["np"]
from scipy.ndimage import gaussian_filter1d

for path,key in ((globals_["arc_source"],"arcSha256"),(globals_["profile_source"],"registrationSha256"),
                 (globals_["old_source"],"previousExtractionSha256")):
    pinned(path,previous[key])
old_records={item["file"]:item for item in previous["results"] if item["source"]==plan["source"]}
results={}
for frame in globals_["old"]:
    if frame["file"] not in old_records:
        continue
    record=globals_["run"](frame)
    frozen=old_records[record["file"]]
    if record["airWavelengthAngstrom"]!=frozen["airWavelengthAngstrom"] or record["rawSha256"]!=frozen["rawSha256"]:
        raise ValueError("Expected raw exposure and wavelength sampling")
    variant=record["variants"][0]
    if {**variant,"method":"bothClose"}!=frozen["variants"][0]:
        raise ValueError("Narrow-stencil baseline did not reproduce")
    results[record["file"]]=record

comparison_path=pinned(root/"compara-stencil-muse-gmos.py",plan["priorComparatorSha256"])
comparison_code=comparison_path.read_text(encoding="utf-8")
start=comparison_code.index("air=np.arange")
end=comparison_code.index("\ntarget=next",start)
scope={"__name__":"shared_index","np":np,"gaussian_filter1d":gaussian_filter1d,
       "observed":previous,"frames":bary}
exec(compile(comparison_code[start:end],str(comparison_path),"exec"),scope)
index,aligned=scope["index"],scope["aligned"]
left,right=sorted(results)
if (left,right)!=("S20241228S0088.fits","S20241228S0089.fits"):
    raise ValueError("Expected two wavelength settings for source 617")
rows=[]
for old_blur in prior_compare["outcomes"]:
    blur=old_blur["extraSpectralSigmaAngstrom"]
    computed={}
    for file,record in results.items():
        wave=np.array(record["airWavelengthAngstrom"])*(1+aligned[file]/299792.458)
        computed[file]={item["method"]:index(wave,np.array(item["normalizedProfile"]),blur)
                        for item in record["variants"]}
        if computed[file]["all"]!=old_blur["observed"][file]:
            raise ValueError("Frozen observed index differs")
    for mode,omissions in modes:
        a,b=computed[left][mode],computed[right][mode]
        delta={key:b[key]-a[key] for key in a}
        rows.append({"spectralSigmaAngstrom":blur,"removedRowsArcsec":omissions,
                     "mode":mode,"difference520Minus510Angstrom":delta})
report={"protocolSha256":PLAN,"baselineReproduced":True,"rows":rows,
        "scienceFootprintUnchanged":True,"causalAttributionVerified":False}
with output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
