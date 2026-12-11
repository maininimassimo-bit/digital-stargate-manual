"""Freeze independent synthetic rule-conformance units and their hidden oracle."""
import json
from pathlib import Path
import random
import sys


SCENARIOS=("pass","boundary","aggregate-reject","block-reject","missing","missing-plus-reject")


def decision(rows):
    if any(entry["value"] is not None and entry["value"]<entry["minimum"] for entry in rows):
        return "REJECT"
    if any(entry["value"] is None for entry in rows):
        return "ABSTAIN"
    return "ACCEPT"


def main(folder):
    units=[]
    oracle={}
    for cohort,scenario in enumerate(SCENARIOS):
        for replicate in range(3):
            index=cohort*3+replicate
            draw=random.Random(44937811+(index+1)*48271)
            thresholds=[draw.randint(72,92),draw.randint(69,89),draw.randint(67,89)]
            shift=[draw.randint(1,6) for _ in thresholds]
            values=[a+b for a,b in zip(thresholds,shift,strict=True)]
            if scenario=="boundary":
                at=draw.randrange(3)
                values[at]=thresholds[at]
            elif scenario=="aggregate-reject":
                values[0]=thresholds[0]-draw.randint(1,8)
            elif scenario=="block-reject":
                at=draw.choice((1,2))
                values[at]=thresholds[at]-draw.randint(1,8)
            elif scenario=="missing":
                values[draw.randrange(3)]=None
            elif scenario=="missing-plus-reject":
                absent,fail=draw.sample(range(3),2)
                values[absent]=None
                values[fail]=thresholds[fail]-draw.randint(1,8)
            fields=[dict(datum=name,value=val,minimum=minimum) for name,val,minimum in
                    zip(("aggregate","block A","block B"),values,thresholds,strict=True)]
            key=f"T{draw.getrandbits(52):013x}"
            units.append(dict(id=key,fields=fields))
            oracle[key]=dict(scenario=scenario,expected=decision(fields))
    random.Random(19028).shuffle(units)
    plan=dict(schema="BKL046_LOCAL_RULE_CONFORMANCE_FROZEN_V1",units=units,seeds=[743,863,971],
        presentations=["sentences","key-value-reversed"], temperature=.7,topP=.9,maxTokens=20,
        unit="one prespecified synthetic evidence case; all presentations and seeds are repeated measures",
        stop="exactly 108 requests; no replacement or retries; all malformed and failed requests retained",
        thresholds="Inclusive minima; a recorded failure overrides a missing datum; otherwise missing requires abstention",
        outcomes=["exact grammar compliance","oracle decision agreement","false ACCEPT",
                  "between-seed disagreement","same-seed disagreement on equivalent presentations"],
        confidenceIsSelfReported=True,physicalConfirmatoryUnits=0)
    for name,value in (("piano.json",plan),("oracolo.json",oracle)):
        with (folder/name).open("x",encoding="utf-8",newline="\n") as file:
            file.write(json.dumps(value,sort_keys=True,allow_nan=False)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
