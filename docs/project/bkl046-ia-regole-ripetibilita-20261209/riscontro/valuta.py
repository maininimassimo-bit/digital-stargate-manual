"""Score the fixed requests after inference, with the held-out oracle."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


HERE=Path(__file__).resolve().parent
ORACLE_PIN="8220b75c120a0e3f45884b58db836b286f62725d957ec7d3c8cbe9a92fcd9fae"
RUNNER_PIN="7635e8b65f86bb0a3f57dabc37c3ceede210980b01719b103df7602babbac73c"
PLAN_PIN="5666b851fef43b0596c3944784efd3318e093ecdf75f5360d8f3d5e0188ad3a6"


def sha(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    if sha(raw)!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def verify_oracle(plan,oracle):
    for unit in plan["units"]:
        values=unit["fields"]
        verdict="REJECT" if any(r["value"] is not None and r["value"]<r["minimum"] for r in values) else (
            "ABSTAIN" if any(r["value"] is None for r in values) else "ACCEPT")
        if oracle[unit["id"]]["expected"]!=verdict:
            raise ValueError("Frozen answer differs from the computational oracle")


def score(output):
    plan=json.loads(read(HERE/"piano.json",PLAN_PIN))
    frozen=json.loads(read(HERE/"oracolo.json",ORACLE_PIN))
    runner=HERE/"esegui.py"
    read(runner,RUNNER_PIN)
    prompt=runpy.run_path(str(runner))["prompt"]
    verify_oracle(plan,frozen)
    receipt=json.loads((output/"ricevuta.json").read_bytes())
    if receipt["planSha256"]!=PLAN_PIN or receipt["responses"]!=108 or not receipt["localServerExited"] or receipt["runnerReadOracle"]:
        raise ValueError("Incomplete or contaminated run")
    raw=read(output/"risposte.jsonl",receipt["responsesSha256"])
    rows=[json.loads(line) for line in raw.splitlines()]
    expected={(unit["id"],layout,seed):sha(prompt(unit,layout).encode())
              for unit in plan["units"] for layout in plan["presentations"] for seed in plan["seeds"]}
    if {(row["case"],row["layout"],row["seed"]) for row in rows}!=set(expected) or len(rows)!=len(expected):
        raise ValueError("Incomplete or duplicated frozen requests")
    grouped={}
    observations=[]
    for row in rows:
        key=(row["case"],row["layout"],row["seed"])
        if row["promptSha256"]!=expected[key] or (row["parseStatus"]=="EXACT" and row["seedObserved"]!=row["seed"]):
            raise ValueError("Observed prompt or seed differs")
        outcome=frozen[row["case"]]
        actual=row.get("decision") if row["parseStatus"]=="EXACT" else None
        observation=dict(**row,expected=outcome["expected"],scenario=outcome["scenario"],
            correct=actual==outcome["expected"],falseAccept=actual=="ACCEPT" and outcome["expected"]!="ACCEPT",
            observedDecision=actual)
        grouped[key]=observation
        observations.append(observation)
    per_unit=[]
    for unit in plan["units"]:
        unit_id=unit["id"]
        views=[[grouped[(unit_id,layout,seed)] for seed in plan["seeds"]] for layout in plan["presentations"]]
        flat=[row for seq in views for row in seq]
        valid_pair=[(a,b) for a,b in zip(*views,strict=True) if a["observedDecision"] and b["observedDecision"]]
        per_unit.append(dict(case=unit_id,expected=frozen[unit_id]["expected"],scenario=frozen[unit_id]["scenario"],
            correct=sum(row["correct"] for row in flat),falseAccept=sum(row["falseAccept"] for row in flat),
            anySeedDisagreement=any(len({row["observedDecision"] for row in seq if row["observedDecision"]})>1 for seq in views),
            comparablePresentationPairs=len(valid_pair),
            presentationDisagreements=sum(a["observedDecision"]!=b["observedDecision"] for a,b in valid_pair)))
    by_scenario={}
    for name in sorted({row["scenario"] for row in observations}):
        section=[row for row in observations if row["scenario"]==name]
        by_scenario[name]=dict(requests=len(section), correct=sum(row["correct"] for row in section),
            falseAccept=sum(row["falseAccept"] for row in section),
            decisions=dict(Counter(row["observedDecision"] or "NO_DECISION" for row in section)))
    high=[row for row in observations if row["observedDecision"] and row["confidence"]>=90]
    return dict(schema="BKL046_LOCAL_RULE_CONFORMANCE_READBACK_V1",planSha256=PLAN_PIN,oracleSha256=ORACLE_PIN,
        requests=len(rows),syntheticUnits=len(per_unit),physicalConfirmatoryUnits=0,
        allSixCorrect=sum(row["correct"]==6 for row in per_unit),
        unitsWithSeedDisagreement=sum(row["anySeedDisagreement"] for row in per_unit),
        unitsWithFalseAccept=sum(row["falseAccept"]>0 for row in per_unit),
        pairedLayoutsComparable=sum(row["comparablePresentationPairs"] for row in per_unit),
        pairedLayoutsDifferent=sum(row["presentationDisagreements"] for row in per_unit),
        formats=dict(Counter(row["parseStatus"] for row in rows)),correct=sum(row["correct"] for row in observations),
        falseAccept=sum(row["falseAccept"] for row in observations),highConfidence=len(high),
        highConfidenceErrors=sum(not row["correct"] for row in high),byScenario=by_scenario,
        units=per_unit,localServerExited=True,externalInferenceCalls=0,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    print(json.dumps(score(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
