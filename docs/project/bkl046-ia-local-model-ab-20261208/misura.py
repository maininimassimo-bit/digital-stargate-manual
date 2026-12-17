"""Compare two local Qwen GGUF assets with a fixed guarded decision input."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import sys


def exact(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def unique_hook(source,token,replacement):
    assert source.count(token)==1
    return source.replace(token,replacement)


def main(runtime, runner, prior, guarded, candidate, output):
    root=Path(__file__).parent
    pin="a085d83801a865edceea6fbc6ab026d46bdb840fada55cc95852a9fb104d6f36"
    plan=json.loads(exact(root/"protocollo.json",pin))
    path=candidate/plan["candidate"]["file"]
    with path.open("rb") as stream:
        assert hashlib.file_digest(stream,"sha256").hexdigest()==plan["candidate"]["sha256"]
    assert path.stat().st_size==plan["candidate"]["bytes"]
    spec_path=prior/"protocollo.json"
    old_spec=json.loads(exact(spec_path,plan["taskProtocolSha256"]))
    task_builder=prior/"misura.py"
    exact(task_builder,plan["taskBuilderSha256"])
    guard_code=guarded/"misura.py"
    exact(guard_code,plan["guardSha256"])
    tasks=runpy.run_path(str(task_builder))["tasks_for"]
    route=runpy.run_path(str(guard_code))["route"]
    baseline=json.loads(exact(guarded/"riscontro.json",plan["baselineReportSha256"]))
    source=exact(runner,old_spec["runnerSha256"]).decode()
    start=source.index("    docs={}")
    end=source.index("    with socket.socket() as test:",start)
    source=(source[:start]+'    chains=("structured","sentence")\n'
             +'    tasks=tasks_for(sources,spec,encode)\n\n'+source[end:])

    token='    spec=json.loads(checked(protocol,PIN))'
    source=unique_hook(source,token,"    PIN=previous_pin\n"+token)
    asset='    exe,=list((runtime/"llama").rglob("llama-server.exe"))'
    source=unique_hook(source,asset,'    assets["weights"]=candidate_weight\n'+asset)
    target="                    try:\n                        reply=request"
    replacement='''                    decision=route(row["left"],row["right"])
                    if decision is not None:
                        rows.append(dict(row,decision=decision,origin="MISSING_OPERAND_GUARD"))
                        continue
                    row["origin"]="LOCAL_MODEL"
                    try:
                        reply=request'''
    source=unique_hook(source,target,replacement)
    source=unique_hook(source,"BKL046_LOCAL_KNOWLEDGE_VERSION_V324_V325_RESULT_V1",
                       "BKL046_LOCAL_MODEL_ASSET_INFERENCE_V1")
    scope=dict(__name__="frozen_inference_runner",tasks_for=tasks,
               previous_pin=plan["taskProtocolSha256"],route=route,candidate_weight=path)
    exec(compile(source,str(runner),"exec"),scope)
    scope["main"](runtime,prior/"fonti",spec_path,output)
    raw=(output/"riscontro.json").read_bytes()
    candidate_result=json.loads(raw)
    before={(r["case"],r["seed"],r["arm"]):r for r in baseline["replies"]}
    outcomes=[]
    for row in candidate_result["replies"]:
        key=(row["case"],row["seed"],row["arm"])
        old=before.pop(key)
        for field in ("promptSha256","expected","left","right","origin"):
            assert old[field]==row[field]
        if row["origin"]=="MISSING_OPERAND_GUARD":
            assert old["decision"]==row["decision"]=="UNKNOWN" and "raw" not in row
        outcomes.append(dict(case=key[0],seed=key[1],arm=key[2],origin=row["origin"],
                             expected=row["expected"],baseline=old["decision"],candidate=row["decision"]))
    assert not before and len(outcomes)==72
    complete=[r for r in outcomes if r["origin"]=="LOCAL_MODEL"]
    assert len(complete)==48
    summary={}
    for arm in ("structured","sentence"):
        rows=[r for r in complete if r["arm"]==arm]
        counts={}
        for model in ("baseline","candidate"):
            counts[model]=dict(correct=sum(r[model]==r["expected"] for r in rows),
                abstained=sum(r[model]=="UNKNOWN" for r in rows),
                invalid=sum(r[model] is None for r in rows),
                explicitErrors=sum(r[model] in ("YES","NO") and r[model]!=r["expected"] for r in rows))
        summary[arm]=dict(requests=len(rows),labelChanged=sum(r["baseline"]!=r["candidate"] for r in rows),
            correctnessDirections=dict(Counter(f'{r["baseline"]==r["expected"]}/{r["candidate"]==r["expected"]}'
                                              for r in rows)),**counts)
    report=dict(schema="BKL046_LOCAL_MODEL_ASSET_AB_RESULT_V1",protocolSha256=pin,
                candidateAsset=plan["candidate"],
                candidateResultSha256=hashlib.sha256(raw).hexdigest(),
                baselineResultSha256=plan["baselineReportSha256"],modelCases=48,
                lookupAbstentions=24,summary=summary,outcomes=outcomes,
                independentConfirmatoryUnits=0,paidProviderCalls=0,nativeExecutions=0,scientificClosures=0)
    with (output/"confronto.json").open("x",encoding="utf-8",newline="\n") as writer:
        json.dump(report,writer,sort_keys=True,allow_nan=False,indent=2)
        writer.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))