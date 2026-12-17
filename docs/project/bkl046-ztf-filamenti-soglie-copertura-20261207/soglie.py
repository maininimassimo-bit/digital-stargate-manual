"""Sensitivity of diffuse flux recovery to the joint tolerance and matched footprint."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from math import isfinite
from pathlib import Path
import sys


PINS = {
    "analytic": "496c1d1bc8cb21485c9841575c169a9141c279b0b1bbb0c3c68b71651091f21a",
    "muse": "68004890dd523144876df7e656c3e8e8304683ff34eafec2ab2f2c319ecdee5d",
}
RULES = ("unmasked", "twoOfThree", "threeOfThree")
TOLERANCES = (.02, .05, .10)
COVERAGES = (0, .50, .80)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(base, key):
    raw = (base / (key+".json")).read_bytes()
    need(sha256(raw).hexdigest()==PINS[key],"SOURCE_PIN:"+key)
    record=json.loads(raw)
    need(record["nativeExecutions"]==record["scientificClosures"]==0,"SOURCE_SCOPE")
    return record


def metrics(row, rule):
    selected=row["rules"][rule]
    values=dict(flux=abs(selected["flux"]-1),l2=selected["l2"],offset=abs(selected["offset"]))
    need(all(isfinite(value) and value>=0 for value in values.values()),"NONFINITE_METRIC")
    need(all(value<=.05 for value in values.values()) is selected["jointAndOffset"],"FROZEN_REPLAY")
    return values


def index(blocks, profiles, key_fields, coverage_field):
    output={}
    for profile in profiles:
        rows={}
        for row in blocks[profile]["rows"]:
            if row["state"]!="MEASURED":
                continue
            key=tuple(row[k] for k in key_fields)
            cov=row[coverage_field]
            need(key not in rows and 0<cov<=1+1e-12,"ROW_SUPPORT")
            rows[key]=dict(coverage=cov,rules={rule:metrics(row,rule) for rule in RULES})
        output[profile]=rows
    return output


def assess(indexed):
    common=sorted(set.intersection(*(set(rows) for rows in indexed.values())))
    need(bool(common),"COMMON_SUPPORT")
    scenarios=[]
    for cov,tol in product(COVERAGES,TOLERANCES):
        eligible=[key for key in common if all(rows[key]["coverage"]>=cov for rows in indexed.values())]
        by_rule={}
        for rule in RULES:
            all_pass=set()
            any_pass=set()
            failures=Counter()
            for key in eligible:
                evaluated=[rows[key]["rules"][rule] for rows in indexed.values()]
                shape_pass=[all(x<=tol for x in values.values()) for values in evaluated]
                if all(shape_pass):
                    all_pass.add(key)
                if any(shape_pass):
                    any_pass.add(key)
                for metric in ("flux","l2","offset"):
                    failures[metric]+=any(values[metric]>tol for values in evaluated)
            by_rule[rule]=dict(unanimous=len(all_pass),shapeDependent=len(any_pass-all_pass),
                               anyShape=len(any_pass),anyShapeFailureByMetric=dict(failures),keys=all_pass)
        baseline=by_rule["unmasked"]["keys"]
        for record in by_rule.values():
            passed=record.pop("keys")
            record.update(gained=sorted(passed-baseline),lost=sorted(baseline-passed))
        scenarios.append(dict(coverage=cov,tolerance=tol,eligible=len(eligible),
                              nights=len({row[-1] for row in eligible}),rules=by_rule))
    return dict(common=len(common),scenarios=scenarios)


def main(base):
    analytic,muse=(read(base,key) for key in ("analytic","muse"))
    need(analytic["originalMorphologyReplayed"] and analytic["heldCohortsFixed"]
         and muse["normalizesObservedMorphologies"] and not muse["usesPhysicalCrossInstrumentScale"],
         "DESIGN_SCOPE")
    fields={}
    for field in ("Cygnus","M20","Orion"):
        analytic_inputs=index(analytic["fields"][field]["profiles"],
                              ("ellipse30","ellipse120"),("positionWidth","amplitude","night"),"templateCoverage")
        muse_inputs=index(muse["fields"][field],("r3-A785","r3-A818","r5-A785","r5-A818"),
                          ("location","amplitude","night"),"coverage")
        fields[field]=dict(analytic=assess(analytic_inputs),muse=assess(muse_inputs))
    return dict(schema="BKL046_ZTF_DIFFUSE_MATCHED_TOLERANCE_SWEEP_V1",
                sourcePins=PINS,thresholds=list(TOLERANCES),coverageCuts=list(COVERAGES),
                fields=fields,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    report=main(Path(sys.argv[1]))
    with Path(sys.argv[2]).open("xb") as stream:
        stream.write((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    for name,groups in report["fields"].items():
        for group,data in groups.items():
            for row in data["scenarios"]:
                if row["tolerance"]==.05:
                    mask=row["rules"]["threeOfThree"]
                    print(name,group,row["coverage"],row["eligible"],row["rules"]["unmasked"]["unanimous"],
                          mask["unanimous"],len(mask["gained"]),len(mask["lost"]))
