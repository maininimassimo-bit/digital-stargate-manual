"""Pilot local F656N interval calibration on different visits and Gaia verification IDs."""
from ast import FunctionDef, parse
from collections import defaultdict
from hashlib import file_digest
import json
import math
from pathlib import Path
import sys

root, work, runtime, scipy, destination = map(Path, sys.argv[1:])
PLAN = "8e7a56a51215c7b424341b4d402d844dd35691f8560caf2ee0ec13240c2908df"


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
prior=root/"BKL046-F656N-NGC6440-indipendenza-UVIS1-20261205"
source=pinned(prior/"verifica.py",plan["supportCodeSha256"])
expected=json.loads(pinned(prior/"riscontro.json",plan["supportResultSha256"]).read_bytes())
eligible=[row for row in expected["assignments"] if len(row["calibration"])==2 and
          all(entry["bothExclusiveAtThreshold"] for entry in row["models"].values())]
if (len(eligible)!=1 or eligible[0]["calibration"]!=plan["calibrationPairs"]
        or eligible[0]["held"]!=plan["testPair"]):
    raise ValueError("Frozen support-based assignment differs")
measurements=defaultdict(dict)


def take(pair, model, pool):
    zero=[delta for _,label,delta,_ in pool[0] if label=="clean"]
    if len(zero)<20:
        raise ValueError("Insufficient frozen zero point")
    middle=sorted(zero)
    offset=(middle[(len(middle)-1)//2]+middle[len(middle)//2])/2
    measurements[pair][model]={sid:(delta-offset,sigma) for sid,label,delta,sigma in pool[2] if label=="clean"}


candidate=source.read_text(encoding="utf-8")
anchor='    roles[tuple(pair)][model]=sets'
candidate=replace_once(candidate,anchor,anchor+'\n    take(pair,model,pool)')
end=candidate.rindex('with destination.open("x"')
globals_={"__name__":"frozen_uvis1_pilot","__file__":str(source),"take":take}
old=sys.argv
try:
    sys.argv=[str(source),str(root),str(prior),str(runtime),str(scipy),str(destination)]
    exec(compile(candidate[:end],str(source),"exec"),globals_)
finally:
    sys.argv=old
if json.loads(json.dumps(globals_["report"]))!=expected:
    raise ValueError("Frozen independence report was not reproduced")

np=globals_["globals_"]["np"]
method=pinned(root/"BKL046-F656N-intervalli-Gaia-crossfit-20261204/verifica.py",plan["scoringCodeSha256"])
text=method.read_text(encoding="utf-8")
scope={"defaultdict":defaultdict,"math":math}
nodes=[node for node in parse(text).body if isinstance(node,FunctionDef) and node.name in ("calibration","score")]
for node in nodes:
    exec(compile("".join(text.splitlines(keepends=True)[node.lineno-1:node.end_lineno]),str(method),"exec"),scope)

roles=globals_["roles"]
held=tuple(plan["testPair"])
pairs=list(map(tuple,plan["calibrationPairs"]))
scored={}
for model,counts in eligible[0]["models"].items():
    hold_all=set.union(*roles[held][model].values())
    cal_all=set.union(*(bucket for pair in pairs for bucket in roles[pair][model].values()))
    training=[{sid:row for sid,row in measurements[pair][model].items() if sid not in hold_all} for pair in pairs]
    test={sid:row for sid,row in measurements[held][model].items() if sid not in cal_all}
    if not all(math.isfinite(e) and math.isfinite(s) and s>0 for part in [*training,test] for e,s in part.values()):
        raise ValueError("Nonfinite residual or uncertainty")
    settings, ids = scope["calibration"](training,None)
    if ids & test.keys() or (len(ids),len(test))!=(counts["calibrationExclusive"],counts["heldExclusive"]):
        raise ValueError("Exclusive Gaia counts changed")
    result=scope["score"](np,[(*row,settings) for row in test.values()])
    scored[model]={"calibration":settings,"test":result,"calibrationRows":sum(map(len,training))}

report={"protocolSha256":PLAN,"supportResultReproduced":True,"testPair":held,
        "calibrationPairs":pairs,"models":scored,"productionSelected":False,"scientificClosures":0}
with destination.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
