"""Measure necessary F656N support on both UVIS chips using the frozen cohort."""
from ast import FunctionDef, parse
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys
import warnings

root, work, runtime, scipy, destination = map(Path, sys.argv[1:])
sys.path[:0] = [str(runtime), str(scipy)]
import numpy as np
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import FITSFixedWarning, WCS

PLAN_SHA = "42e0a9dc4edbb6ef8291d783ffa30d8968b1df1ef6d9d51700eccae75d205e8e"
DIRECTORIES = {
    "BKL046-F656N-NGC6440-intervalli-profilo-v710": "555e18a0a551a5caa82ed1c3e383f0630df6e10e9b42c5df2ff1040384c26d30",
    "BKL046-F656N-NGC6440-visite-estese-20261204": "1a80319e30ef9a35ea74bcd181770b2cf5b067902324d96890601864c95a0d42",
    "BKL046-F656N-NGC6440-DQ-prova-riservata-20261204": "a246f6f19ae5b17c12a46d14ded09996b09267f7805cb85684b6129ccc0fa685",
    "BKL046-F656N-NGC6440-coorte-integrale-20261204": "7842465f67aa73062e140bf0a9c24016e7ca8df12f188fa59f1df144f44d0e43",
}
CLASSES = {(False,False):"clean",(True,False):"left",(False,True):"right",(True,True):"both"}


def pinned(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest() != expected:
            raise ValueError(f"Hash differs for {path.name}")
    return path


def from_source(path, name, truncate=None):
    text = path.read_text(encoding="utf-8")
    node = next(node for node in parse(text).body if isinstance(node,FunctionDef) and node.name==name)
    method = text.splitlines(keepends=True)[node.lineno-1:node.end_lineno]
    if truncate:
        start, separator = truncate
        index = [i for i,line in enumerate(method) if line.startswith(start)]
        if len(index)!=1:
            raise ValueError("Frozen crop anchor differs")
        method = method[:index[0]]+[separator+"\n"]
    namespace = {}
    exec(compile("".join(method),str(path),"exec"),namespace)
    return namespace[name]


plan = json.loads(pinned(work/"protocollo.json", PLAN_SHA).read_bytes())
cohort = root/next(reversed(DIRECTORIES))
frozen = json.loads(pinned(cohort/"protocollo.json", plan["frozenCohortSha256"]).read_bytes())
historical = json.loads(pinned(cohort/"riscontro.json",plan["frozenUVIS2ResultSha256"]).read_bytes())
crop_source = pinned(root/"BKL046-F656N-Gaia-ritaglio-DQ-reale-20261204/verifica.py",plan["sourceCropSha256"])
crop = from_source(crop_source,"crop",("    basis = lambda mask:",
                                      "    return dict(seed=seed.tolist(),masked=bool((core & ~use).any()))"))
profile = pinned(root/"BKL046-F656N-30Dor-profilo-stellare-v707/profili.py",
                 "5add902b24675ee4077a90ba379e4436c70b2df4be1fc136f5f0a01f490e9659")
split = from_source(profile,"split")
first = root/next(iter(DIRECTORIES))
selector = pinned(first/"verifica.py","2af43348cecc078b1badbf2161b20a1f8826ae0a8699802b48672c22fd286206")
old_args = sys.argv
try:
    sys.argv = [str(selector),str(root),str(runtime)]
    catalogue = runpy.run_path(str(selector))["catalogue"]
finally:
    sys.argv = old_args
ids, stars, _ = catalogue(first/"gaia-response.json",plan["gaiaSha256"])


def read_exposure(path, entry):
    pinned(path,entry["sha256"])
    if path.stat().st_size != entry["bytes"]:
        raise ValueError("FLC size differs")
    output = {}
    with fits.open(path,memmap=True,do_not_scale_image_data=True) as hdus:
        head = hdus[0].header
        if (head["ROOTNAME"].lower(),head["FILTER"],int(head["PROPOSID"]))!=(entry["root"],"F656N",13410):
            raise ValueError("Unexpected FLC identity")
        epoch = Time((head["EXPSTART"]+head["EXPEND"])/2,format="mjd",scale="utc").jyear-2016
        ra,dec,pma,pmd,_,_=stars.T
        world=np.column_stack((ra+pma*epoch/(3_600_000*np.cos(np.deg2rad(dec))),dec+pmd*epoch/3_600_000))
        for sci in (hdu for hdu in hdus if hdu.name=="SCI"):
            chip=sci.header["CCDCHIP"]
            if chip in output or sci.header["BUNIT"].strip().upper()!="ELECTRONS":
                raise ValueError("Duplicate chip or unexpected unit")
            err,dq=hdus["ERR",sci.ver],hdus["DQ",sci.ver]
            if any(hdu.shape!=sci.shape or hdu.header.get("BSCALE",1)!=1 for hdu in (sci,err,dq)):
                raise ValueError("Unexpected extension geometry or scale")
            if any(hdu.header.get("BZERO",0)!=0 or hdu.header["BITPIX"]>=0 for hdu in (sci,err)):
                raise ValueError("Unexpected science or error storage")
            if dq.header["BITPIX"]!=16 or dq.header.get("BZERO",0) not in (0,32768):
                raise ValueError("Unexpected DQ storage")
            bits=np.asarray(dq.data,dtype=np.int32)+dq.header.get("BZERO",0)
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore",category=FITSFixedWarning)
                xy=WCS(sci.header, fobj=hdus).all_world2pix(world,0,quiet=True)
            result={}
            for sid,seed in zip(ids,xy,strict=True):
                value=crop(np,sci.data,err.data,bits,seed,head["EXPTIME"])
                if value is not None:
                    result[sid]=value
            output[chip]=result
        if set(output)!={1,2} or output[1].keys() & output[2].keys():
            raise ValueError("Wrong chip set or ambiguous source assignment")
    return output


exposures={}
for dirname,pin in DIRECTORIES.items():
    folder=root/dirname
    manifest=json.loads(pinned(folder/"ingressi.json",pin).read_bytes())
    if manifest["gaiaSha256"]!=plan["gaiaSha256"]:
        raise ValueError("Gaia identity differs")
    for entry in manifest["files"]:
        key=entry["root"]
        if key in exposures or entry["file"]!=key+"-flc.fits":
            raise ValueError("Repeated exposure or unexpected FLC leaf")
        exposures[key]=read_exposure(folder/entry["file"],entry)
        print(f"Verified FLC {len(exposures)}/30: {key}",flush=True)

prior={tuple(row["exposures"]):row for row in historical["pairs"]}
pairs=frozen["differentDatePairs"]
if len(exposures)!=30 or len(pairs)!=420 or len(prior)!=420:
    raise ValueError("Unexpected frozen scope")
rows=[]
for a,b in pairs:
    by_chip={}
    for chip in (1,2):
        left,right=exposures[a][chip],exposures[b][chip]
        shared=left.keys() & right.keys()
        groups=[Counter() for _ in range(3)]
        for sid in shared:
            u,v=left[sid],right[sid]
            if "reason" not in u and "reason" not in v:
                groups[split(v["seed"])][CLASSES[u["masked"],v["masked"]]]+=1
        by_chip[chip]={"geometryCommon":len(shared),
                      "counts":{label:[group[label] for group in groups] for label in CLASSES.values()}}
    old=prior[a,b]
    if by_chip[2]["geometryCommon"]!=old["geometryCommon"] or by_chip[2]["counts"]!=old["beforeProfileNumericalCuts"]:
        raise ValueError(f"UVIS2 reference row differs for {a}/{b}")
    pooled={label:[u+v for u,v in zip(by_chip[1]["counts"][label],by_chip[2]["counts"][label],strict=True)]
            for label in CLASSES.values()}
    rows.append({"pair":[a,b],"byChip":by_chip,"pooled":pooled})

def summarize(pool):
    best = max(item["clean"][0] for item in pool)
    return {"maxCleanZeroPoint":best,"pairsWithCleanZeroPointAtThreshold":
            sum(item["clean"][0]>=plan["minimumPerGroup"] for item in pool),
            "pairsWithThreeCleanGroupsAtThreshold":
            sum(min(item["clean"])>=plan["minimumPerGroup"] for item in pool)}

report={"protocolSha256":PLAN_SHA,"uvIs2RowsReproduced":420,"rows":rows,
        "summary":{"uvis1":summarize([row["byChip"][1]["counts"] for row in rows]),
                   "uvis2":summarize([row["byChip"][2]["counts"] for row in rows]),
                   "pooled":summarize([row["pooled"] for row in rows])},
        "crossChipCalibrationQualified":False,"photometricEndpointsMeasured":False,
        "scientificClosures":0}
with destination.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
print(json.dumps(report["summary"]))
