"""Count eligible masked UVIS1 verification sources on separate visits."""
from collections import defaultdict
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
import sys

root, work, runtime, scipy, destination = map(Path, sys.argv[1:])
PLAN = "5a652657043e830980b942fdf81a2cfd664e37e0389e47326077bb1abc111619"
CLASSES = ("left","right","both")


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
source=pinned(prior/"verifica.py",plan["independenceCodeSha256"])
expected=json.loads(pinned(prior/"riscontro.json",plan["independenceResultSha256"]).read_bytes())
masked=defaultdict(dict)


def capture(pair, model, pool):
    masked[pair][model]={label:{sid for sid,kind,_,_ in pool[2] if kind==label} for label in CLASSES}


candidate=source.read_text(encoding="utf-8")
anchor='    roles[tuple(pair)][model]=sets'
candidate=replace_once(candidate,anchor,anchor+'\n    capture(pair,model,pool)')
end=candidate.rindex('with destination.open("x"')
globals_={"__name__":"masked_support","__file__":str(source),"capture":capture}
old=sys.argv
try:
    sys.argv=[str(source),str(root),str(prior),str(runtime),str(scipy),str(destination)]
    exec(compile(candidate[:end],str(source),"exec"),globals_)
finally:
    sys.argv=old
if json.loads(json.dumps(globals_["report"]))!=expected:
    raise ValueError("Frozen independence result was not reproduced")

roles=globals_["roles"]
pairs=list(roles)
disjoint=globals_["visits_disjoint"]
# Assert that the collected masked populations have the exact frozen counts.
for row in globals_["expected"]["pairs"]:
    for model, result in row["models"].items():
        if any(len(masked[tuple(row["exposures"])][model][label])!=result["categories"][label]["stars"]
               for label in CLASSES):
            raise ValueError("Masked participant count differs")


def participants(pair, model):
    return set.union(*roles[pair][model].values(), *masked[pair][model].values())


def counts(calibration, held, model):
    training=roles[calibration][model]["verify"]
    cal_other=participants(calibration,model)
    test_other=participants(held[0],model) | participants(held[1],model)
    training_exclusive=training-test_other
    result={}
    for label in CLASSES:
        first,last=(masked[pair][model][label] for pair in held)
        exclusive=(first|last)-cal_other
        result[label]={"individual":[len(first),len(last)],"sharedBetweenTestPairs":len(first&last),
                       "exclusiveTestUnique":len(exclusive),
                       "bothSidesAtThreshold":min(len(exclusive),len(training_exclusive))>=plan["minimumPerSide"]}
    return {"exclusiveCleanCalibration":len(training_exclusive),"classes":result}


rows=[]
for calibration in pairs:
    for held in combinations([pair for pair in pairs if pair!=calibration],2):
        if disjoint((calibration,*held)):
            rows.append({"calibration":calibration,"testPairs":held,
                         "models":{name:counts(calibration,held,name) for name in roles[calibration]}})
if len(rows)!=6:
    raise ValueError("Unexpected visit-disjoint assignment count")
report={"protocolSha256":PLAN,"priorResultReproduced":True,"assignments":rows,
        "intervalCoverageEstimated":False,"scientificClosures":0}
with destination.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
