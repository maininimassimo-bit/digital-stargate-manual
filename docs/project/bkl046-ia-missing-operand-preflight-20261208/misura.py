"""Check explicit operand absence before local inference."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


def exact(path, pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def route(left,right):
    for value in (left,right):
        if value is not None and type(value) not in (int,bool):
            raise ValueError("UNSUPPORTED_OPERAND_TYPE")
    return "UNKNOWN" if left is None or right is None else None


def contract_checks():
    cases=((None,0,"UNKNOWN"),(False,None,"UNKNOWN"),(None,None,"UNKNOWN"),
           (False,0,None),(0,0,None),(True,False,None))
    assert all(route(a,b)==expected for a,b,expected in cases)
    invalid=[("",1),([],None),({},2),(float("nan"),1),(1.0,1)]
    for a,b in invalid:
        try:
            route(a,b)
        except ValueError as exc:
            assert str(exc)=="UNSUPPORTED_OPERAND_TYPE"
        else:
            raise AssertionError("invalid operand admitted")
    return dict(valid=len(cases),invalidRefused=len(invalid))


def main(runtime, runner, previous, output):
    root=Path(__file__).parent
    q=contract_checks()
    pin="0c7a45a8059991a3e12cb3d8bba7da52cc22afb6e8b25b4449cd2540f15a2f60"
    plan=json.loads(exact(root/"protocollo.json",pin))
    old_protocol=json.loads(exact(previous/"protocollo.json",plan["taskProtocolSha256"]))
    program=previous/"misura.py"
    exact(program,plan["taskBuilderSha256"])
    old_report=json.loads(exact(previous/"riscontro.json",plan["priorResultSha256"]))
    builder=runpy.run_path(str(program))["tasks_for"]
    raw=exact(runner,old_protocol["runnerSha256"]).decode()
    start=raw.index("    docs={}")
    end=raw.index("    with socket.socket() as test:",start)
    raw=(raw[:start]+'    chains=("structured","sentence")\n'
             +'    tasks=tasks_for(sources,spec,encode)\n\n'+raw[end:])
    guard='    spec=json.loads(checked(protocol,PIN))'
    target="                    try:\n                        reply=request"
    replacement='''                    decision=route(row["left"],row["right"])
                    if decision is not None:
                        rows.append(dict(row,decision=decision,origin="MISSING_OPERAND_GUARD"))
                        continue
                    row["origin"]="LOCAL_MODEL"
                    try:
                        reply=request'''
    assert raw.count(guard)==raw.count(target)==1
    raw=raw.replace(guard,"    PIN=previous_pin\n"+guard).replace(target,replacement).replace(
        "BKL046_LOCAL_KNOWLEDGE_VERSION_V324_V325_RESULT_V1","BKL046_LOCAL_MISSING_OPERAND_RUN_V1")
    scope=dict(__name__="frozen_inference_runner",tasks_for=builder,
               previous_pin=plan["taskProtocolSha256"],route=route)
    exec(compile(raw,str(runner),"exec"),scope)
    scope["main"](runtime,previous/"fonti",previous/"protocollo.json",output)
    run_raw=(output/"riscontro.json").read_bytes()
    current=json.loads(run_raw)
    baseline={(r["case"],r["seed"],r["arm"]):r for r in old_report["replies"]}
    changes=[]
    origin=Counter()
    for current_row in current["replies"]:
        key=(current_row["case"],current_row["seed"],current_row["arm"])
        old=baseline.pop(key)
        for field in ("promptSha256","expected","left","right"):
            assert current_row[field]==old[field]
        origin[current_row["origin"]]+=1
        if current_row["origin"]=="MISSING_OPERAND_GUARD":
            assert current_row["decision"]=="UNKNOWN" and "raw" not in current_row
            assert current_row["left"] is None or current_row["right"] is None
        else:
            assert current_row["left"] is not None and current_row["right"] is not None
        if current_row["decision"]!=old["decision"]:
            changes.append(dict(case=key[0],seed=key[1],arm=key[2],
                                old=old["decision"],current=current_row["decision"],
                                origin=current_row["origin"]))
    assert not baseline and origin=={"MISSING_OPERAND_GUARD":24,"LOCAL_MODEL":48}
    assert current["paidProviderCalls"]==current["nativeExecutions"]==current["scientificClosures"]==0
    analysis=dict(schema="BKL046_LOCAL_MISSING_OPERAND_AUDIT_V1",protocolSha256=pin,
                  reportsSha256=dict(previous=plan["priorResultSha256"],guarded=digest_bytes(run_raw)),
                  contractCases=q,originCounts=dict(origin),summaryBefore=old_report["summary"],
                  summaryAfter=current["summary"],changedDecisions=changes,
                  completeCaseLabelChanges=sum(r["origin"]=="LOCAL_MODEL" for r in changes),
                  missingCaseLabelChanges=sum(r["origin"]=="MISSING_OPERAND_GUARD" for r in changes),
                  independentConfirmatoryUnits=0)
    with (output/"confronto.json").open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(analysis,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


def digest_bytes(raw):
    return sha256(raw).hexdigest()


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))