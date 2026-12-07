"""Evaluate paired fit/test omissions without pooling overlapping Gaia XP cohorts."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

DRIVER="ca51583d20258e0799e7735e4a891b162b46ed6899e2e267a96cbbaf73fc298f"
REFERENCE="541914afb7771171355ae9751f8f62cf123fee74a79acb4f6ed965d34002dc1e"
PROTOCOL="ae37196dcfcc5c32842f1c217178e5f1c2c794ac45a0d854c75908ea5d7344b4"

base,packages,dll,output=map(Path,sys.argv[1:])
study=base/"BKL046-CFA-GaiaXP-Debayer-Colori-20261207"


def read(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"{path.name}: pin differs")
    return raw


protocol=json.loads(read(Path(__file__).with_name("protocollo.json"),PROTOCOL))
reference=json.loads(read(study/"riscontro.json",REFERENCE))
env={}
driver=study/"confronta-gaia.py"
text=read(driver,DRIVER).decode("utf-8-sig")
saved=sys.argv
try:
    sys.argv=[str(driver),*map(str,(base,packages,dll,output))]
    exec(compile(text[:text.index("\nevidence = {}")],str(driver),"exec"),env)
finally:
    sys.argv=saved
np=env["np"]
minimum=protocol["minimumRetainedPerCohort"]
tie=protocol["scoreTieMag"]
epsilon=protocol["numericReplayToleranceMag"]


def linear_p90(values):
    ordered=sorted(values)
    index=.9*(len(ordered)-1)
    left=int(index)
    part=index-left
    return ordered[left]+part*(ordered[min(left+1,len(ordered)-1)]-ordered[left])


def score(fit,test):
    if min(len(fit),len(test))<minimum:
        return None
    zeros=np.median(fit,axis=0)
    expected=[median(map(float,fit[:,route])) for route in (0,1)]
    answer={}
    for policy,offset in (("sharedCfaOffset",np.repeat(zeros[0],2)),("routeSpecificOffsets",zeros)):
        result=np.quantile(np.abs(test-offset),.9,axis=0)
        pure=[linear_p90(abs(float(value)-expected[0 if policy=="sharedCfaOffset" else route])
                        for value in test[:,route]) for route in (0,1)]
        if any(abs(a-b)>epsilon for a,b in zip(result,pure,strict=True)):
            raise ValueError("Independent quantile mismatch")
        answer[policy]=dict(p90ByRoute=result.tolist(),delta=float(result[1]-result[0]))
    return answer


def sign(value):
    return "debayer" if value<-tie else "direct" if value>tie else "tie"


def summarize(rows,full,fit_only,test_only,policy):
    baseline=sign(full[policy]["delta"])
    counts=dict(debayer=0,direct=0,tie=0,insufficient=0)
    interactions=0
    values=[]
    for row in rows:
        result=row["scores"]
        if result is None:
            counts["insufficient"]+=1
            continue
        value=result[policy]["delta"]
        values.append(value)
        label=sign(value)
        counts[label]+=1
        left=fit_only[row["fitIndex"]]
        right=test_only[row["heldoutIndex"]]
        if (baseline!="tie" and label not in {baseline,"tie"} and left is not None and right is not None and
            sign(left[policy]["delta"])==sign(right[policy]["delta"])==baseline):
            interactions+=1
    return dict(baseline=baseline,counts=counts,deltaMinMax=[min(values),max(values)] if values else None,
                reversalsOnlyInCombination=interactions)


def compare(field,build):
    cohort=env["join"][field]["rows"]
    data=build({row["rawId"] for row in cohort})
    complete=env["compare"](field,cohort,data)
    if complete!=reference["fields"][field]:
        raise ValueError("Previous endpoint changed")
    fit=[row for row in cohort if row["fit"] and data[row["rawId"]]["A"]["state"]=="MEASURED"]
    test=[row for row in cohort if not row["fit"] and all(val["state"]=="MEASURED" for val in data[row["rawId"]].values())]
    if {row["sourceId"] for row in fit}&{row["sourceId"] for row in test}:
        raise ValueError("Shared Gaia identity")
    predictions={row["sourceId"]:row for row in env["prediction"]["fields"][field]["perStar"]}
    summary={}
    for model in env["RESPONSES"][field]:
        def errors(rows,cal):
            return np.asarray([np.mean(data[row["rawId"]][cal]["magnitudesByRouteHalf"],axis=1)-
                predictions[row["sourceId"]]["colors"][model] for row in rows])
        training=errors(fit,"A")
        by_cal={}
        for cal in "AB":
            holdout=errors(test,cal)
            full=score(training,holdout)
            for key,entry in full.items():
                np.testing.assert_array_equal(entry["p90ByRoute"],
                    complete["models"][model]["heldout"][cal][key]["p90AbsoluteResidualMagByRoute"])
            fit_groups=[np.delete(training,index,axis=0) for index in range(len(fit))]
            heldout_groups=[np.delete(holdout,index,axis=0) for index in range(len(test))]
            fit_only=[score(group,holdout) for group in fit_groups]
            test_only=[score(training,group) for group in heldout_groups]
            rows=[dict(fitIndex=i,heldoutIndex=j,scores=score(a,b))
                  for i,a in enumerate(fit_groups) for j,b in enumerate(heldout_groups)]
            by_cal[cal]=dict(noOmission=full,fitOnly=fit_only,heldoutOnly=test_only,joint=rows,
                            summary={key:summarize(rows,full,fit_only,test_only,key) for key in full})
        summary[model]=by_cal
    return dict(fitUsed=len(fit),heldoutUsed=len(test),newIndependentStars=0,models=summary)


result=dict(schema="BKL046_RGGB_GAIA_XP_CROSSED_OMISSIONS_V1",protocolSha256=PROTOCOL,driverSha256=DRIVER,
    referenceSha256=REFERENCE,actualFieldDataReplayed=True,independentQuantileReproduced=True,
    inputsDisjointWithinEachField=True,confidenceCoverageEstimated=False,
    nativeExecutions=0,scientificClosures=0,
    fields={field:compare(field,build) for field,build in (("M8M20",env["m8_data"]),("IC1805",env["ic_data"]))})
with output.open("x",encoding="utf-8",newline="\n") as writer:
    writer.write(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n")
