"""Evaluate the frozen 30 Dor interval widths on independent Gaia IDs in UVIS1."""
from copy import deepcopy
from hashlib import file_digest
import json
from pathlib import Path
import sys

root, work, runtime, scipy, destination = map(Path, sys.argv[1:])
PLAN = "23e52b75cab4d8c8111865b1dbc00fdb2e5ce077d823d06995d1418b989328d0"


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
calibration=root/"BKL046-F656N-intervalli-Gaia-crossfit-20261204/misura.json"
cal=json.loads(pinned(calibration,plan["calibrationSha256"]).read_bytes())
cal_gaia=root/"BKL046-F656N-verifica-visite-30Dor-v702/gaia-mast-response.json"
target_gaia=root/"BKL046-F656N-NGC6440-intervalli-profilo-v710/gaia-response.json"
sources=[
    json.loads(pinned(path,plan[key]).read_bytes())
    for path,key in ((cal_gaia,"calibrationGaiaSha256"),(target_gaia,"targetGaiaSha256"))
]
groups=[{str(row["source_id"]) for row in item["data"]} for item in sources]
if any(item["status"]!="COMPLETE" or len(ids)!=len(item["data"]) or not ids
       for item,ids in zip(sources,groups,strict=True)) or groups[0] & groups[1]:
    raise ValueError("Calibration and target Gaia catalogues are incomplete or overlap")
width_rules={name:item["fullCalibration"] for name,item in cal["models"].items()}


def transfer_score(np, values, nominal, model):
    errors=nominal/1.96
    rule=width_rules[model]
    widths={"nominal":nominal,"scalar":rule["scalar"]*errors,
            "floor":1.96*np.hypot(errors,rule["floor"])}
    absolute=np.abs(values)
    return {name:{"covered":int((absolute<=width).sum()),
                  "medianHalfWidth":float(np.median(width)),
                  "p90HalfWidth":float(np.percentile(width,90)),
                  "meanIntervalScore":float(np.mean(2*width+40*np.maximum(0,absolute-width)))}
            for name,width in widths.items()}


candidate=source.read_text(encoding="utf-8")
anchor='scope=obs["compare"].__globals__.copy()'
wrapped = """source=replace_once(source,'                                  withinNominal=int((np.abs(values)<=widths).sum()))',
                    '''                                  withinNominal=int((np.abs(values)<=widths).sum()))
                    if label=="clean":
                        result["transferred"]=transfer_score(np, values, widths, model)''')
scope=obs["compare"].__globals__.copy()
scope["transfer_score"]=transfer_score"""
candidate=replace_once(candidate,anchor,wrapped)
end=candidate.index('with destination.open("x"')
globals_={"__name__":"frozen_uvis1_transfer","__file__":str(source),"transfer_score":transfer_score}
old=sys.argv
try:
    sys.argv=[str(source),str(root),str(prior),str(runtime),str(scipy),str(destination)]
    exec(compile(candidate[:end],str(source),"exec"),globals_)
finally:
    sys.argv=old

scored=globals_["result"]
baseline=deepcopy(scored)
rows=[]
for pair,copy in zip(scored["pairs"],baseline["pairs"],strict=True):
    profiles={}
    for name,model in pair["models"].items():
        sample=model["categories"]["clean"]
        width=copy["models"][name]["categories"]["clean"].pop("transferred")
        if sample["stars"]<plan["minimumPairClass"] or width["nominal"]["covered"]!=sample["withinNominal"]:
            raise ValueError("Transfer changed the frozen nominal evaluation")
        profiles[name]={"stars":sample["stars"],"intervals":width}
    rows.append({"pair":pair["exposures"],"models":profiles})
if baseline!=expected or len(rows)!=6:
    raise ValueError("Frozen UVIS1 feasibility result was not reproduced")

report={"protocolSha256":PLAN,"calibrationSha256":plan["calibrationSha256"],
        "nominalResultReproduced":True,"catalogueRows":[len(group) for group in groups],
        "sharedGaiaIDs":0,"pairs":rows,"maskedCoverageMeasured":False,
        "methodSelected":False,"scientificClosures":0}
with destination.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")
