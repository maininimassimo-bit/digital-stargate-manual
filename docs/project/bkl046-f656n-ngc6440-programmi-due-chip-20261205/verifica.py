"""Measure UVIS1 support across archival NGC 6440 programs without changing the paired method."""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

root, work, runtime, scipy, destination = map(Path, sys.argv[1:])
PLAN = "eb5ba225f6af35c944a4682e636c1a0ee1df63e06d4e27bf4d5890e1da681a1e"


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
prior=root/"BKL046-F656N-NGC6440-coorte-due-chip-20261205"
cross=root/"BKL046-F656N-NGC6440-programmi-incrociati-20261204"
selection=json.loads(pinned(cross/"protocollo.json",plan["crossProgramPlanSha256"]).read_bytes())
historical=json.loads(pinned(cross/"riscontro.json",plan["crossProgramResultUVIS2Sha256"]).read_bytes())
intake=json.loads(pinned(cross/"ingressi-combinati.json",plan["crossProgramIntakeSha256"]).read_bytes())
source=pinned(prior/"verifica.py",plan["sameProgramCodeSha256"])
candidate=source.read_text(encoding="utf-8")
candidate=replace_once(candidate,'(entry["root"],"F656N",13410)',
                       '(entry["root"],"F656N",entry.get("program",13410))')
end=candidate.index("\nexposures={}")
globals_={"__name__":"read_frozen_wfc3_support","__file__":str(source)}
old=sys.argv
try:
    sys.argv=[str(source),str(root),str(prior),str(runtime),str(scipy),str(destination)]
    exec(compile(candidate[:end],str(source),"exec"),globals_)
finally:
    sys.argv=old
read_exposure=globals_["read_exposure"]
split=globals_["split"]
classes=globals_["CLASSES"]
if intake["gaiaSha256"]!=selection["gaiaSha256"] or selection["gaiaSha256"]!=globals_["plan"]["gaiaSha256"]:
    raise ValueError("Frozen Gaia sample differs")
needed=selection["crossProgramPairs"]
first_keys={first for first,_ in needed}
last_keys={last for _,last in needed}
if (len(first_keys),len(last_keys),len(needed),len(set(map(tuple,needed))))!=(30,4,120,120):
    raise ValueError("Frozen pair scope differs")

exposures={}
for dirname,pin in globals_["DIRECTORIES"].items():
    folder=root/dirname
    manifest=json.loads(pinned(folder/"ingressi.json",pin).read_bytes())
    if manifest["gaiaSha256"]!=intake["gaiaSha256"]:
        raise ValueError("Frozen Gaia population differs")
    for entry in manifest["files"]:
        key=entry["root"]
        if key in exposures or key not in first_keys or entry["file"]!=key+"-flc.fits":
            raise ValueError("Unexpected 2014 exposure")
        exposures[key]=read_exposure(folder/entry["file"],entry)
        print(f"Verified FLC {len(exposures)}/34: {key}",flush=True)
for entry in intake["files"]:
    key=entry["root"]
    if key in exposures or key not in last_keys or entry["file"]!=key+"-flc.fits":
        raise ValueError("Unexpected 2017 exposure")
    folder=root/entry["directory"] if "directory" in entry else cross
    exposures[key]=read_exposure(folder/entry["file"],{**entry,"program":plan["secondProgram"]})
    print(f"Verified FLC {len(exposures)}/34: {key}",flush=True)

prior_rows={tuple(row["exposures"]):row for row in historical["pairs"]}
rows=[]
for a,b in needed:
    by_chip={}
    for chip in (1,2):
        left,right=exposures[a][chip],exposures[b][chip]
        shared=left.keys() & right.keys()
        groups=[Counter() for _ in range(3)]
        for sid in shared:
            u,v=left[sid],right[sid]
            if "reason" not in u and "reason" not in v:
                groups[split(v["seed"])][classes[u["masked"],v["masked"]]]+=1
        by_chip[chip]={"geometryCommon":len(shared),
                      "counts":{label:[group[label] for group in groups] for label in classes.values()}}
    former=prior_rows[a,b]
    if by_chip[2]["geometryCommon"]!=former["geometryCommon"] or by_chip[2]["counts"]!=former["beforeProfileNumericalCuts"]:
        raise ValueError(f"UVIS2 reference row differs for {a}/{b}")
    pooled={label:[u+v for u,v in zip(by_chip[1]["counts"][label],by_chip[2]["counts"][label],strict=True)]
            for label in classes.values()}
    rows.append({"pair":[a,b],"byChip":by_chip,"pooled":pooled})

def summarize(pool):
    minimum=plan["minimumPerGroup"]
    return {"maxCleanZeroPoint":max(item["clean"][0] for item in pool),
            "pairsWithCleanZeroPointAtThreshold":sum(item["clean"][0]>=minimum for item in pool),
            "pairsWithThreeCleanGroupsAtThreshold":sum(min(item["clean"])>=minimum for item in pool),
            "pairsWithCleanZeroPointAndMaskedVerificationAtThreshold":{
                label:sum(item["clean"][0]>=minimum and item[label][2]>=minimum for item in pool)
                for label in ("left","right","both")
            }}

report={"protocolSha256":PLAN,"UVIS2RowsReproduced":120,"rows":rows,
        "summary":{"uvis1":summarize([row["byChip"][1]["counts"] for row in rows]),
                   "uvis2":summarize([row["byChip"][2]["counts"] for row in rows]),
                   "pooled":summarize([row["pooled"] for row in rows])},
        "crossChipCalibrationQualified":False,"photometricEndpointsMeasured":False,"scientificClosures":0}
with destination.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
print(json.dumps(report["summary"]))
