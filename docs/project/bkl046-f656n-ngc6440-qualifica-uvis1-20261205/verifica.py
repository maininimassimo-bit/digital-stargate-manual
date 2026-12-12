"""Apply the frozen F656N UVIS2 estimator on the six eligible archival UVIS1 pairs."""
from ast import FunctionDef, parse
from hashlib import file_digest
import inspect
import json
from pathlib import Path
import runpy
import sys

root, work, runtime, scipy, destination = map(Path, sys.argv[1:])
sys.path[:0] = [str(runtime), str(scipy)]
import numpy as np
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

PLAN_SHA = "e460fd1300467fb5cfce213f6ce0bd0522a106afc77f36ccca22f01f08985bf7"
DIRECTORIES = {
    "BKL046-F656N-NGC6440-intervalli-profilo-v710": "555e18a0a551a5caa82ed1c3e383f0630df6e10e9b42c5df2ff1040384c26d30",
    "BKL046-F656N-NGC6440-visite-estese-20261204": "1a80319e30ef9a35ea74bcd181770b2cf5b067902324d96890601864c95a0d42",
    "BKL046-F656N-NGC6440-DQ-prova-riservata-20261204": "a246f6f19ae5b17c12a46d14ded09996b09267f7805cb85684b6129ccc0fa685",
    "BKL046-F656N-NGC6440-coorte-integrale-20261204": "7842465f67aa73062e140bf0a9c24016e7ca8df12f188fa59f1df144f44d0e43",
}
GAIA = "67a730380310ec8d789cea1548e79a796e31c6061f17fe2502f8dbe89823c509"


def pinned(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=expected:
            raise ValueError(f"Hash differs for {path.name}")
    return path


def replace_once(source, old, new):
    if source.count(old)!=1:
        raise ValueError(f"Expected one code anchor: {old}")
    return source.replace(old,new,1)


plan=json.loads(pinned(work/"protocollo.json",PLAN_SHA).read_bytes())
screen_path=root/"BKL046-F656N-NGC6440-coorte-due-chip-20261205/riscontro.json"
screen=json.loads(pinned(screen_path,plan["pairScreenSha256"]).read_bytes())
pairs=[item["pair"] for item in screen["rows"] if min(item["byChip"]["1"]["counts"]["clean"])>=20]
if pairs!=plan["pairs"] or len(pairs)!=6 or plan["chip"]!=1:
    raise ValueError("Frozen pair selection differs")
needed={key for pair in pairs for key in pair}
first=root/next(iter(DIRECTORIES))
selector=pinned(first/"verifica.py","2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206")
old_args=sys.argv
try:
    sys.argv=[str(selector),str(root),str(runtime)]
    catalogue=runpy.run_path(str(selector))["catalogue"]
finally:
    sys.argv=old_args
ids,tracks,_=catalogue(first/"gaia-response.json",GAIA)

profile=pinned(root/"BKL046-F656N-30Dor-profilo-stellare-v707/profili.py",
               "5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659")
p=runpy.run_path(str(profile),init_globals=dict(np=np,fits=fits,WCS=WCS,Time=Time,cKDTree=cKDTree,
                                               least_squares=least_squares))
aper=p["namespace"](root/"BKL046-F656N-30Dor-apertura-frazionaria-v704/apertura.py",p["APERTURE"])
engine_file=root/"BKL046-NGC1850-F656N-flussi-ripetuti-v699/misura-flussi.py"
engine=p["namespace"](engine_file,p["ENGINE"])
method=pinned(root/"BKL046-F656N-Gaia-ritaglio-DQ-reale-20261204/verifica.py",
              "e7850ca28a838d15cc6f992a12a75a961e628b970549762214a74d6ed657adeb")
obs=runpy.run_path(str(method))
underlying=p["aperture"](aper["photocall"](engine["photometry"]),aper["fractions"])

def photometry(science,err,dq,xy,exptime,radius):
    if radius!=3:
        return None
    cut=obs["crop"](np,science,err,dq,xy,exptime)
    if cut is None:
        return None
    intact=underlying(science,err,dq,xy,exptime,radius) if cut.get("masked") is False else None
    return {"crop":cut,"intact":intact or {}}

# Only the detector assignment changes in the original calibrated frame loader.
engine_source=pinned(engine_file,p["ENGINE"]).read_text(encoding="utf-8")
node=next(entry for entry in parse(engine_source).body
          if isinstance(entry,FunctionDef) and entry.name=="load")
content="".join(engine_source.splitlines(keepends=True)[node.lineno-1:node.end_lineno])
loader=replace_once(content,'h.header["CCDCHIP"]==2','h.header["CCDCHIP"]==1')
env=engine["load"].__globals__
env["photometry"]=photometry
exec(compile(loader,str(engine_file),"exec"),env)
load_chip_one=env["load"]

files={}
for dirname,digest in DIRECTORIES.items():
    folder=root/dirname
    manifest=json.loads(pinned(folder/"ingressi.json",digest).read_bytes())
    if manifest["gaiaSha256"]!=GAIA:
        raise ValueError("Wrong Gaia population")
    for row in manifest["files"]:
        key=row["root"]
        if key in needed:
            if key in files or row["file"]!=key+"-flc.fits":
                raise ValueError("Repeated or wrong FLC")
            path=folder/row["file"]
            if path.stat().st_size!=row["bytes"]:
                raise ValueError("Wrong FLC size")
            files[key]=(folder,row)

if set(files)!=needed:
    raise ValueError("Eligible pair FLC missing")
pam=fits.getdata(pinned(work/"UVIS1wfc3_map.fits",plan["pamSha256"]))
if pam.shape!=(2051,4096) or not np.all(np.isfinite(pam)&(pam>0)):
    raise ValueError("UVIS1 PAM geometry or values differ")
cache={}
# The legacy loader performs its own SHA-256 verification before opening each FLC.
for key in sorted(needed):
    folder,row=files[key]
    env["FITS"]={key:(row["file"],row["sha256"])}
    cache[key]=load_chip_one(folder,key,ids,tracks,pam)
    print(f"Measured cutouts {len(cache)}/{len(needed)}: {key}",flush=True)

source=inspect.getsource(obs["compare"])
source=replace_once(source,'            raise ValueError("Too few independently trained profiles")',
                    '            output.append(dict(exposures=[a,b], geometric=len(common), cleanTrainingPairs=len(train), status="insufficient_profile_training", models={}))\n            continue')
source=replace_once(source,'cleanTrainingPairs=len(train), models={})','cleanTrainingPairs=len(train), status="profile_fitted", models={})')
scope=obs["compare"].__globals__.copy()
exec(compile(source,str(method),"exec"),scope)
proxy={"load":lambda _dataset,key,_ids,_tracks,_pam:cache[key]}
result=scope["compare"](np,p,proxy,work,pairs,ids,tracks,pam)
result["schema"]="BKL046_NGC6440_UVIS1_FROZEN_PHOTOMETRIC_FEASIBILITY_V1"
result["protocolSha256"]=PLAN_SHA
result["pamSha256"]=plan["pamSha256"]
result["chip"]=1
result["transferredIntervalCoverageMeasured"]=False
with destination.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
print(json.dumps([{"pair":r["exposures"],"training":r["cleanTrainingPairs"],"status":r["status"]} for r in result["pairs"]]))
