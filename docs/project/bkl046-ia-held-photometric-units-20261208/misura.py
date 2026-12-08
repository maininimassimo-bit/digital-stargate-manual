"""Compare unit-aware prompts and exact normalized operands with a frozen local model."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent
PLAN_PIN="69aa0c3c3093fc0a2a0c66c63e2a5b2dd59f894dba719dcc18d84600e583a615"
UNITS={"mag":("mag",Decimal(1)),"mmag":("mag",Decimal(".001")),
       "fraction":("fraction",Decimal(1)),"percent":("fraction",Decimal(".01")),
       "count":("count",Decimal(1))}


def exact(path,digest):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def forms(spec, encode):
    docs={name:json.loads(exact(ROOT/"fonti"/(name+".json"),item["sha256"]),parse_float=Decimal)
          for name,item in spec["sources"].items()}

    def resolve(expression):
        if expression is None:
            return None
        if len(expression)==2:
            value,unit=expression
        else:
            name,route,unit=expression
            value=docs[name]
            for piece in route.split("/"):
                value=value[piece]
        number=Decimal(value)
        if not number.is_finite():
            raise ValueError("Nonfinite evidence value")
        return {"value":format(number,"f"),"unit":unit}

    def normalize(item):
        if not item or item["unit"] not in UNITS:
            return None
        unit,ratio=UNITS[item["unit"]]
        return {"value":format(Decimal(item["value"])*ratio,"f"),"unit":unit}

    all_tasks=[]
    for case,left,op,right,expected in spec["cases"]:
        literal_left,literal_right=resolve(left),resolve(right)
        a,b=normalize(literal_left),normalize(literal_right)
        support=a is not None and b is not None and a["unit"]==b["unit"]
        if not support:
            compared="UNKNOWN"
        else:
            x,y=Decimal(a["value"]),Decimal(b["value"])
            choices={"<":x<y,">":x>y,"==":x==y}
            compared="YES" if choices[op] else "NO"
        if compared!=expected:
            raise ValueError(f"Frozen label mismatch: {case}")
        for arm,p,q in (("typed",literal_left,literal_right),("normalized",a,b)):
            user=encode({"a":p,"b":q,"operator":op})
            prompt=("<|im_start|>system\n"+spec["prompt"]+"<|im_end|>\n<|im_start|>user\n"+
                    user+"<|im_end|>\n<|im_start|>assistant\n")
            all_tasks.append(dict(case=case,arm=arm,left=p,right=q,expected=expected,
                                  inputSupported=support,prompt=prompt))
    return all_tasks


def main(runtime, runner, output):
    protocol=ROOT/"protocollo.json"
    plan=json.loads(exact(protocol,PLAN_PIN))
    source=exact(runner,plan["runnerSha256"]).decode()
    start=source.index("    docs={}")
    end=source.index("    with socket.socket() as test:",start)
    source=source[:start]+'    chains=("typed","normalized")\n    tasks=forms(spec,encode)\n\n'+source[end:]
    changes={
        'PIN="7f1eae37cbcae81d1fe42bfffd4d10da506ce561c90e43f9a132e76dbcd64126"':'PIN=plan_pin',
        '                    try:\n                        reply=request':'''                    if not row["inputSupported"]:
                        rows.append(dict(row,decision="UNKNOWN",origin="UNIT_GUARD"))
                        continue
                    row["origin"]="LOCAL_MODEL"
                    try:
                        reply=request''',
        "BKL046_LOCAL_KNOWLEDGE_VERSION_V324_V325_RESULT_V1":"BKL046_LOCAL_PHOTOMETRIC_UNITS_RESULT_V1"
    }
    for old,new in changes.items():
        if source.count(old)!=1:
            raise ValueError("Runner instrumentation differs")
        source=source.replace(old,new)
    scope=dict(__name__="frozen_inference_runner",forms=forms,plan_pin=PLAN_PIN)
    exec(compile(source,str(runner),"exec"),scope)
    scope["main"](runtime,ROOT,protocol,output)
    raw=(output/"riscontro.json").read_bytes()
    report=json.loads(raw)
    actual=[row for row in report["replies"] if row["origin"]=="LOCAL_MODEL"]
    guarded=[row for row in report["replies"] if row["origin"]=="UNIT_GUARD"]
    if len(actual)!=72 or len(guarded)!=18 or any(row["decision"]!="UNKNOWN" or "raw" in row for row in guarded):
        raise ValueError("Unexpected qualification roster")
    if any(row["decision"] is None for row in actual):
        raise ValueError("Unusable model response")
    by_key={(row["case"],row["seed"],row["arm"]):row for row in actual}
    pairs=[(row,by_key[row["case"],row["seed"],"normalized"]) for row in actual if row["arm"]=="typed"]
    summary=dict(schema="BKL046_LOCAL_PHOTOMETRIC_UNITS_SUMMARY_V1",protocolSha256=PLAN_PIN,
                 modelReportSha256=sha256(raw).hexdigest(),decidableCases=12,guardedCases=3,
                 localInferenceCalls=len(actual),guardedRequests=len(guarded),pairedInferenceComparisons=len(pairs),
                 labelChanges=sum(a["decision"]!=b["decision"] for a,b in pairs),
                 correctedOnlyAfterNormalization=sum(a["decision"]!=a["expected"] and b["decision"]==b["expected"] for a,b in pairs),
                 correctOnlyWithTypedInput=sum(a["decision"]==a["expected"] and b["decision"]!=b["expected"] for a,b in pairs),
                 changedCases=sorted({a["case"] for a,b in pairs if a["decision"]!=b["decision"]}),
                 byArm=report["summary"],independentConfirmatoryUnits=0,
                 paidProviderCalls=0,nativeExecutions=0,scientificClosures=0)
    with (output/"sintesi.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(summary,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))