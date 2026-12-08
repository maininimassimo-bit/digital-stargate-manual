"""Compare two lossless relation representations on pinned BKL-046 evidence."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def exact(path, pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def tasks_for(sources, spec, encode):
    docs={name:json.loads(exact(sources/f"{name}.json",pin)) for name,pin in spec["pins"].items()}
    assert len(spec["cases"])==12 and len({row[0] for row in spec["cases"]})==12
    tasks=[]
    for case,source,keys,comparison,b in spec["cases"]:
        value=docs[source]
        for key in keys:
            if key not in value:
                value=None
                break
            value=value[key]
        a=value
        if a is None:
            expected="UNKNOWN"
        elif comparison==">":
            assert type(a) is type(b) is int
            expected="YES" if a>b else "NO"
        elif comparison=="==":
            assert type(a) in (int,bool) and type(b) in (int,bool)
            expected="YES" if type(a) is type(b) and a==b else "NO"
        else:
            raise ValueError("COMPARISON")
        evidence=dict(b=b)
        if a is not None:
            evidence["a"]=a
        views={
          "structured":dict(left="a",relation=comparison,right="b"),
          "sentence":"a is greater than b" if comparison==">" else "a equals b"
        }
        for arm,claim in views.items():
            user=encode(dict(claim=claim,evidence=evidence))
            prompt=("<|im_start|>system\n"+spec["prompt"]+"<|im_end|>\n<|im_start|>user\n"+
                    user+"<|im_end|>\n<|im_start|>assistant\n")
            tasks.append(dict(case=case,arm=arm,left=a,right=b,expected=expected,prompt=prompt))
    assert all(sum(row["expected"]==value and row["arm"]=="structured" for row in tasks)==4
               for value in ("YES","NO","UNKNOWN"))
    return tasks


def main(runtime, runner, output):
    root=Path(__file__).parent
    spec_path=root/"protocollo.json"
    pin="a7a7b6377632966fc9af19a3a02b40ff2dcbc6b4a081769e195f09b430d0d38d"
    spec=json.loads(exact(spec_path,pin))
    source=exact(runner,spec["runnerSha256"]).decode()
    start=source.index("    docs={}")
    end=source.index("    with socket.socket() as test:",start)
    source=(source[:start]+'    chains=("structured","sentence")\n'
             +'    tasks=tasks_for(sources,spec,encode)\n\n'+source[end:])
    guard='    spec=json.loads(checked(protocol,PIN))'
    assert source.count(guard)==1 and source.count("BKL046_LOCAL_KNOWLEDGE_VERSION_V324_V325_RESULT_V1")==1
    source=source.replace(guard,"    PIN=protocol_pin\n"+guard).replace(
        "BKL046_LOCAL_KNOWLEDGE_VERSION_V324_V325_RESULT_V1","BKL046_LOCAL_RELATION_ADAPTER_COMPARISON_V1")
    scope=dict(__name__="frozen_inference_runner",tasks_for=tasks_for,protocol_pin=pin)
    exec(compile(source,str(runner),"exec"),scope)
    scope["main"](runtime,root/"fonti",spec_path,output)


if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))