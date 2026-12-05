"""Count visit-disjoint and source-disjoint support for confirmation on UVIS1."""
from collections import defaultdict
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
import sys

root, work, runtime, scipy, destination = map(Path, sys.argv[1:])
PLAN = "7ae30a83542dd53e930436aa51e66ebd2ef5f222330d96e63779294f5ebb510f"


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
prior=root/"BKL046-F656N-NGC6440-qualifica-UVIS1-20261205"
source=pinned(prior/"verifica.py",plan["qualificationCodeSha256"])
expected=json.loads(pinned(prior/"riscontro.json",plan["qualificationResultSha256"]).read_bytes())
roles=defaultdict(dict)


def collect(pair, model, train, pool):
    sets={"profile": set(train),
          "zero": {key for key,kind,_,_ in pool[0] if kind=="clean"},
          "verify": {key for key,kind,_,_ in pool[2] if kind=="clean"}}
    if any(sets[first]&sets[second] for first,second in combinations(sets,2)):
        raise ValueError("A source appears in different roles within one pair")
    roles[tuple(pair)][model]=sets


candidate=source.read_text(encoding="utf-8")
anchor='scope=obs["compare"].__globals__.copy()'
wrapped = """source=replace_once(source,'            zero_rows = [delta for _,label,delta,_ in pool[0] if label == "clean"]',
                    '            collect((a,b),model,train,pool)\\n            zero_rows = [delta for _,label,delta,_ in pool[0] if label == "clean"]')
scope=obs["compare"].__globals__.copy()
scope["collect"]=collect"""
candidate=replace_once(candidate,anchor,wrapped)
end=candidate.index('with destination.open("x"')
globals_={"__name__":"frozen_uvis1_confirmation","__file__":str(source),"collect":collect}
old=sys.argv
try:
    sys.argv=[str(source),str(root),str(prior),str(runtime),str(scipy),str(destination)]
    exec(compile(candidate[:end],str(source),"exec"),globals_)
finally:
    sys.argv=old
if globals_["result"]!=expected:
    raise ValueError("Frozen UVIS1 feasibility result was not reproduced")

pairs=[tuple(row["exposures"]) for row in expected["pairs"]]
metadata={key:{"visit":key[:6],"date":value[0]["date"]} for key,value in globals_["cache"].items()}
for entry in expected["pairs"]:
    visit_models=roles[tuple(entry["exposures"])]
    for model, result in entry["models"].items():
        membership=visit_models[model]
        if (len(membership["profile"])!=entry["cleanTrainingPairs"]
            or len(membership["zero"])!=result["cleanZeroPointPairs"]
            or len(membership["verify"])!=result["categories"]["clean"]["stars"]):
            raise ValueError("Role membership differs from the frozen population")


def visits_disjoint(selection):
    keys=[key for pair in selection for key in pair]
    return all(len({metadata[key][field] for key in keys})==len(keys) for field in ("visit","date"))


def support(hold, alternatives, model):
    hold_roles=roles[hold][model]
    parts=[roles[pair][model] for pair in alternatives]
    cal_test=set.union(*(item["verify"] for item in parts))
    cal_all=set.union(*(bucket for item in parts for bucket in item.values()))
    hold_all=set.union(*hold_roles.values())
    independent_test=hold_roles["verify"]-cal_all
    independent_cal=cal_test-hold_all
    minimum=plan["minimumVerificationStars"]
    return {"heldObserved":len(hold_roles["verify"]),"calibrationObservedUnique":len(cal_test),
            "heldExclusive":len(independent_test),"calibrationExclusive":len(independent_cal),
            "sharedVerification":len(cal_test & hold_roles["verify"]),
            "bothExclusiveAtThreshold":min(len(independent_test),len(independent_cal))>=minimum}


configs=[]
for held in pairs:
    other=[pair for pair in pairs if pair!=held]
    for count in range(1,len(other)+1):
        for calibration in combinations(other,count):
            if visits_disjoint((held,*calibration)):
                configs.append({"held":held,"calibration":calibration,
                                "models":{name:support(held,calibration,name) for name in roles[held]}})
if not configs or max(len(row["calibration"]) for row in configs)!=2:
    raise ValueError("Visit-independent pair structure differs")
report={"protocolSha256":PLAN,"nominalResultReproduced":True,"observations":metadata,
        "distinctVisits":len({item["visit"] for item in metadata.values()}),
        "distinctDates":len({item["date"] for item in metadata.values()}),
        "assignments":configs,"coverageRefit":False,"scientificClosures":0}
with destination.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
