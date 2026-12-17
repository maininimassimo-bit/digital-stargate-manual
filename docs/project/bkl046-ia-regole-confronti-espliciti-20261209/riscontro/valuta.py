"""Compare the annotation-only run and baseline by the exact case, layout and seed."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"BKL046-IA-Regole-Ripetibilita-20261209"
RESULT=HERE.parent/"BKL046-IA-Regole-Ripetibilita-Riscontro-20261209"
VARIANT="865308cf2b4c09fba746c8c7a39144ff370ded663c56f5749e707d62f3903f08"
PLAN="5666b851fef43b0596c3944784efd3318e093ecdf75f5360d8f3d5e0188ad3a6"
ORACLE="8220b75c120a0e3f45884b58db836b286f62725d957ec7d3c8cbe9a92fcd9fae"
BASE_RECEIPT="9fb1b0c02189e532c7d9834fdf16e8055fdc6ff7a377957bd75f415210967547"
BASE_ROWS="49fc87e6e76354c59d63a0c8bc4441e0d62fa7af62daf666d52cbb07640002d3"


def sha(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    if sha(raw)!=pin:
        raise ValueError(f"{path.name} differs")
    return raw


def parse(raw,plan,renderer):
    rows=[json.loads(line) for line in raw.splitlines()]
    matrix={}
    expected={(unit["id"],layout,seed):sha(renderer(unit,layout).encode())
              for unit in plan["units"] for layout in plan["presentations"] for seed in plan["seeds"]}
    for row in rows:
        key=tuple(row[name] for name in ("case","layout","seed"))
        if key in matrix or expected.get(key)!=row["promptSha256"]:
            raise ValueError("Unexpected presentation or repeated case/seed")
        status=row["parseStatus"]
        if status=="EXACT" and (row["seedObserved"]!=row["seed"] or row["decision"] not in ("ACCEPT","REJECT","ABSTAIN")
                               or not 0<=row["confidence"]<=100):
            raise ValueError("Malformed successful output or seed readback")
        matrix[key]=row
    if len(matrix)!=108 or set(matrix)!=set(expected):
        raise ValueError("Incomplete observation count")
    return matrix


def actual(row):
    return row.get("decision") if row["parseStatus"]=="EXACT" else None


def analyze(rows,plan,oracle):
    paired=0
    disagreements=0
    unstable=0
    all_correct=0
    for unit in plan["units"]:
        key=unit["id"]
        views=[[actual(rows[key,layout,seed]) for seed in plan["seeds"]] for layout in plan["presentations"]]
        for a,b in zip(*views,strict=True):
            if a is not None and b is not None:
                paired+=1
                disagreements+=a!=b
        unstable+=any(len({val for val in view if val is not None})>1 for view in views)
        all_correct+=all(v==oracle[key]["expected"] for view in views for v in view)
    correct=sum(actual(row)==oracle[key[0]]["expected"] for key,row in rows.items())
    false_accept=sum(actual(row)=="ACCEPT" and oracle[key[0]]["expected"]!="ACCEPT" for key,row in rows.items())
    high=[(key,row) for key,row in rows.items() if actual(row) is not None and row["confidence"]>=90]
    return dict(correct=correct,falseAccept=false_accept,allSixCorrect=all_correct,unitsWithSeedDisagreement=unstable,
                pairedLayoutsComparable=paired,pairedLayoutsDifferent=disagreements,highConfidence=len(high),
                highConfidenceErrors=sum(actual(row)!=oracle[key[0]]["expected"] for key,row in high),
                formats=dict(Counter(row["parseStatus"] for row in rows.values())))


def main(output):
    plan=json.loads(read(BASE/"piano.json",PLAN))
    oracle=json.loads(read(BASE/"oracolo.json",ORACLE))
    module=HERE/"esegui.py"
    read(module,VARIANT)
    api,rendered=runpy.run_path(str(module))["load"]()
    base=json.loads(read(RESULT/"ricevuta.json",BASE_RECEIPT))
    receipt=json.loads((output/"ricevuta.json").read_bytes())
    for name in ("planSha256","checkedRuntimeMembers","modelSha256","runtimeArchiveSha256","responses",
                 "runnerReadOracle","externalInferenceCalls","nativeExecutions","localServerExited"):
        if base[name]!=receipt[name]:
            raise ValueError(f"Variant inference custody differs: {name}")
    before=parse(read(RESULT/"risposte.jsonl",BASE_ROWS),plan,api["prompt"])
    after=parse(read(output/"risposte.jsonl",receipt["responsesSha256"]),plan,rendered)
    scope=json.loads((output/"annotazioni.json").read_bytes())
    if not scope["annotationsOnly"] or scope["oracleRead"] or scope["basePlanSha256"]!=PLAN:
        raise ValueError("Unexpected variant scope")
    paired=[]
    for key in before:
        a,b=before[key],after[key]
        if a["promptSha256"]==b["promptSha256"]:
            raise ValueError("Annotation did not change the prompt")
        label=oracle[key[0]]["expected"]
        paired.append(dict(case=key[0],layout=key[1],seed=key[2],scenario=oracle[key[0]]["scenario"],expected=label,
            before=actual(a),after=actual(b),oldCorrect=actual(a)==label,newCorrect=actual(b)==label))
    scenarios={}
    for name in sorted({row["scenario"] for row in paired}):
        rows=[row for row in paired if row["scenario"]==name]
        scenarios[name]=dict(requests=len(rows),beforeCorrect=sum(row["oldCorrect"] for row in rows),
                             afterCorrect=sum(row["newCorrect"] for row in rows),
                             afterDecisions=dict(Counter(row["after"] or "NO_DECISION" for row in rows)))
    return dict(schema="BKL046_LOCAL_RULE_ANNOTATED_PAIRED_READBACK_V1",planSha256=PLAN,oracleSha256=ORACLE,
        comparisons=len(paired),syntheticUnits=18,newIndependentUnits=0,physicalConfirmatoryUnits=0,
        before=analyze(before,plan,oracle),after=analyze(after,plan,oracle),
        corrected=sum(row["newCorrect"] and not row["oldCorrect"] for row in paired),
        regressed=sum(row["oldCorrect"] and not row["newCorrect"] for row in paired),
        scenarioSummary=scenarios,paired=paired,externalInferenceCalls=0,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
