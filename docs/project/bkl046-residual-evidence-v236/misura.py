from collections import Counter,defaultdict
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile

def h(raw):
    return sha256(raw).hexdigest()

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

def summarize(rows,roles,endpoints):
    values={}
    for role in roles:
        values[role]={metric:median(item["metrics"][role][metric] for item in rows)
                      for metric in endpoints}
    return values

def ratios(metrics,role,endpoints):
    return {metric:metrics[role][metric]/metrics["circular"][metric] for metric in endpoints}

def choose(training,roles,endpoints,tol):
    normalized={role:ratios(training,role,endpoints) for role in roles}
    qualifying=[role for role in roles[1:] if all(value<1-tol for value in normalized[role].values())]
    return dict(pixel=min(roles,key=lambda role:training[role]["pixelL2"]),
                flux=min(roles,key=lambda role:training[role]["absIntegrated"]),
                joint=min(qualifying,key=lambda role:max(normalized[role].values())) if qualifying else None)

def verdict(ratios,tol):
    pixel,flux=(ratios[key] for key in ("pixelL2","absIntegrated"))
    lower=[key for key,value in ratios.items() if value<1-tol]
    higher=[key for key,value in ratios.items() if value>1+tol]
    if len(lower)==2:
        return "bothBetter"
    if len(higher)==2:
        return "bothWorse"
    if not lower and not higher:
        return "tie"
    if len(lower)==1 and len(higher)==1:
        return "pixelOnly" if pixel<1 else "fluxOnly"
    return "betterAndTied" if lower else "worseAndTied"

def main(spec,source,report):
    plan=json.loads(spec.read_bytes())
    require(h(source.read_bytes())==plan["sourceArchiveSha256"],"source archive changed")
    with ZipFile(source) as z:
        raw=z.read("riepilogo.json")
    require(h(raw)==plan["sourceReportSha256"],"source report changed")
    src=json.loads(raw)
    roles,endpoints,tol=(plan[key] for key in ("roles","endpoints","relativeTieTolerance"))
    require(src["pixels"]==11604 and len(src["exposures"])==44 and src["nativeExecutions"]==0,"source coverage changed")
    groups=defaultdict(list)
    seen=set()
    for visit in src["visits"]:
        target=visit["target"]
        key=(target,visit["chip"],visit["band"],visit["visit"])
        require(target in plan["targets"] and key not in seen,"unexpected or repeated visit")
        seen.add(key)
        for role in roles:
            for endpoint in endpoints:
                value=visit["metrics"][role][endpoint]
                require(isfinite(value) and value>=0 and
                        (role!="circular" or value>0),"invalid metric")
        groups[key[:3]].append(visit)
    transfers=[]
    results={key:Counter() for key in ("pixel","flux","joint")}
    for (target,chip,band),rows in sorted(groups.items()):
        trainer=next(other for other in plan["targets"] if other!=target)
        training_rows=groups.get((trainer,chip,band),[])
        values=dict(target=target,trainer=trainer,chip=chip,band=band,visits=len(rows),
                    trainingVisits=len(training_rows),heldVisits=[item["visit"] for item in rows])
        if min(len(rows),len(training_rows))<plan["minimumVisits"]:
            transfers.append(dict(values,status="UNSUPPORTED"))
            continue
        training=summarize(training_rows,roles,endpoints)
        selections=choose(training,roles,endpoints,tol)
        testing=summarize(rows,roles,endpoints)
        rules={}
        for rule,role in selections.items():
            if role is None:
                rules[rule]=dict(status="ABSTAIN_TRAINING")
                results[rule]["abstained"]+=1
                continue
            ratio=ratios(testing,role,endpoints)
            outcome=verdict(ratio,tol)
            visits=[dict(visit=item["visit"],ratios=ratios(item["metrics"],role,endpoints)) for item in rows]
            results[rule][outcome]+=1
            rules[rule]=dict(role=role,trainingRatios=ratios(training,role,endpoints),
                             heldMedianRatios=ratio,outcome=outcome,heldVisits=visits)
        transfers.append(dict(values,status="EVALUATED",rules=rules))
    data=dict(protocolSha256=h(spec.read_bytes()),sourceReportSha256=plan["sourceReportSha256"],
        inputExposures=44,inputPixels=11604,transfers=transfers,
        counts={key:dict(sorted(counter.items())) for key,counter in results.items()},
        newExposures=0,nativeRuns=0,scientificClosures=0)
    with report.open("xb") as out:
        out.write((json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
    print(json.dumps(data["counts"]))

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
