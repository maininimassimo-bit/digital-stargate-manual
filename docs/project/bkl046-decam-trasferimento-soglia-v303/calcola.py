from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).parent

def pinned(path,pin):
    data=Path(path).read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path}")
    return data

def flatten(doc):
    records=[]
    for field,obj in doc["fields"].items():
        for level,profiles in obj["injections"].items():
            for width,offsets in profiles.items():
                for offset,visits in offsets.items():
                    for visit,stars in visits.items():
                        for sid,record in stars.items():
                            ratio=record.get("ratios",{}).get("constant")
                            if (record["status"]=="OK")!=(ratio is not None):
                                raise ValueError("Invalid source of measures")
                            magnitude=None if ratio is None else ratio*int(level)
                            if magnitude is not None and not math.isfinite(magnitude):
                                raise ValueError("Nonfinite aperture")
                            records.append({"field":field,"visit":visit,"source":sid,"flux":int(level),
                                            "width":int(width),"offset":offset,"measured":magnitude,"status":record["status"]})
    identity={(r["field"],r["visit"],r["source"],r["flux"],r["width"],r["offset"]) for r in records}
    if len(identity)!=len(records) or len(records)!=960:
        raise ValueError("Unexpected grid cardinality")
    return records

def deviation(r):
    return abs(r["measured"]-r["flux"])

def evaluate(training,test,target):
    fit=[r for r in training if r["measured"] is not None]
    maximum=max(fit,key=deviation)
    bound=deviation(maximum)
    threshold=(1+1/target)*bound
    metrics=Counter()
    by_level={}
    for level in sorted({r["flux"] for r in test}):
        rows=[r for r in test if r["flux"]==level]
        totals=Counter()
        for r in rows:
            if r["measured"] is None:
                totals["invalid"]+=1
                continue
            totals["valid"]+=1
            d=deviation(r)
            totals["trainingBoundViolations"]+=(d>bound)
            good=d<=target*r["flux"]
            allowed=r["measured"]>=threshold
            totals["truthWithinLimit" if good else "truthOverLimit"]+=1
            if allowed:
                totals["accepted"]+=1
                totals["falseSafe" if not good else "acceptedWithinLimit"]+=1
            else:
                totals["abstained"]+=1
        by_level[str(level)]=dict(totals)
        metrics.update(totals)
    accepted_all=[int(k) for k,v in by_level.items() if v.get("valid",0)>0 and v.get("accepted",0)==v["valid"]]
    return {"BDetectorUnits":bound,"thresholdDetectorUnits":threshold,"trainingMaximumRecord":maximum,
            "trainingValid":len(fit),"counts":dict(metrics),"byLevel":by_level,
            "lowestTestedLevelAllValidAccepted":min(accepted_all,default=None)}

plan=json.loads(pinned(ROOT/"protocollo.json","587a999541b54707b271a4a99f51c219eda7487adf9b5dcd591e8381212072eb"))
doc=json.loads(pinned("O:/BKL046-DECam-iniezioni-flusso-comune-v301/riscontro.json",plan["recoverySha256"]))
records=flatten(doc)
fields=sorted({r["field"] for r in records})
out_field={}
out_visit={}
for field in fields:
    in_field=[r for r in records if r["field"]==field]
    out_field[field]=evaluate([r for r in records if r["field"]!=field],in_field,plan["target"])
    out_visit[field]={visit:evaluate([r for r in in_field if r["visit"]!=visit],
                                     [r for r in in_field if r["visit"]==visit],plan["target"])
                      for visit in sorted({r["visit"] for r in in_field})}
report={"schema":plan["schema"],"fieldHeldOut":out_field,"visitHeldOut":out_visit,
        "scientificClosures":0,"productionQualified":False}
with Path(sys.argv[1]).open("x", encoding="utf-8", newline="\n") as out:
    out.write(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
