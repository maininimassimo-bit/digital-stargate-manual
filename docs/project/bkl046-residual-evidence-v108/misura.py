"""Transfer the empirical repeatability term without fitting on the target pair."""
from hashlib import sha256
import json
from math import isclose, sqrt
from pathlib import Path
from statistics import NormalDist, median
import sys

PLAN="ac9bd5cbe1ba15a8df0d6e77a5c68889b4e548c09b72613869fce265a2f12074"
NORMAL_ABS_MEDIAN=NormalDist().inv_cdf(.75)
MODES=("background","samePair","otherPairs")


def load(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError("Input mismatch: "+path.name)
    return json.loads(raw)


def put(path,obj):
    raw=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes()==raw


def coverage(rows):
    return {"stars":len(rows),"counts":{
        key:{"oneSigma":sum(row["z2"][key]<=1 for row in rows),
             "twoSigma":sum(row["z2"][key]<=4 for row in rows)}
        for key in MODES}}


def main(root,ccd,application,noise,cohort):
    plan=load(root/"protocollo.json",PLAN)
    stars=load(application,plan["applicationSha256"])
    input_tiles=load(noise,plan["maskSha256"])["fieldMeasurements"]
    pairs={row["family"]:tuple(row["runs"]) for row in load(cohort,plan["acquisitionSha256"])["fields"]}
    assert all(len(run_pair)==2 for run_pair in pairs.values())
    assert len(set(run for run_pair in pairs.values() for run in run_pair))==8
    rows=load(ccd,plan["ccdStudySha256"])
    fields=plan["fields"]
    grouped={k:[r for r in rows if r["field"]==k] for k in fields}
    assert all(grouped.values()) and sum(map(len,grouped.values()))==len(rows)==692
    floors={field:median(abs(r["correctedFractionalDifference"]) for r in group)
                 /(sqrt(2)*NORMAL_ABS_MEDIAN) for field,group in grouped.items()}
    complete=[]
    reports=[]
    for field in fields:
        app={r["sourceId"]:r for r in stars[field]}
        tiles={(t["ccd"],*t["center"]):t["apertures"]["7"] for t in input_tiles[field]["tiles"]}
        heldout_runs=set(pairs[field])
        training={name:floors[name] for name in fields if heldout_runs.isdisjoint(pairs[name])}
        assert len(training)==3 and field not in training
        transferred=median(training.values())
        sensitivity={k:median(v for name,v in training.items() if name!=k) for k in training}
        fitted=[]
        for row in grouped[field]:
            old=app[row["sourceId"]]
            assert old["ccd"]==row["ccd"] and row["ccd"] not in row["calibrationCCDs"]
            assert old["bin"]==row["gaiaBin"]
            scale=row["scale"]
            a,b=old["fluxA"],scale*old["fluxB"]
            mean=(a+b)/2
            d2=(a-b)**2/2
            calibrators=[tiles[tuple(key)] for key in old["calibrators"]]
            assert len(calibrators)==4 and min(a,b)>0
            base=median((t["varA"]+scale**2*t["varB"]-2*scale*t["cross"])/2 for t in calibrators)
            assert base>0
            background=d2/base
            same=d2/(base+(mean*row["relativeFloor"])**2)
            assert isclose(background,row["correctedBackgroundZSquared"],rel_tol=1e-12,abs_tol=1e-12)
            assert isclose(same,row["empiricalTotalZSquared"],rel_tol=1e-12,abs_tol=1e-12)
            fitted.append({"sourceId":row["sourceId"],"field":field,"ccd":row["ccd"],"gaiaBin":row["gaiaBin"],
                           "z2":{"background":background,"samePair":same,
                                 "otherPairs":d2/(base+(mean*transferred)**2)},
                           "dropTrainingPairAtTwoSigma":{k:d2<=4*(base+(mean*v)**2)
                                                        for k,v in sensitivity.items()}})
        expected={r["sourceId"] for r in grouped[field]}
        assert len(expected)==len(fitted) and {r["sourceId"] for r in fitted}==expected
        reports.append({"field":field,"targetRuns":pairs[field],"trainingPairs":training,
                        "estimatedRelativeFloor":transferred,"fieldFloorDiagnostic":floors[field],
                        "byBrightness":[{"gaiaBin":j,**coverage([r for r in fitted if r["gaiaBin"]==j])}
                                        for j in (0,1)],
                        "leaveTrainingPairOutAtTwoSigma":{k:sum(r["dropTrainingPairAtTwoSigma"][k] for r in fitted)
                                                        for k in sensitivity},
                        **coverage(fitted)})
        complete.extend(fitted)
    aggregate=coverage(complete)
    assert aggregate["counts"]["background"]["twoSigma"]==50
    assert aggregate["counts"]["samePair"]["twoSigma"]==611
    put(root/"riscontro.json",complete)
    put(root/"riepilogo.json",{"schema":plan["schema"],"axis":plan["axis"],"protocolSha256":PLAN,
         "fields":reports,"aggregateDescriptive":aggregate,"scientificClosure":False,"pixInsightStarted":False})


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
