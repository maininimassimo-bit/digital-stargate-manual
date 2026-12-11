"""Run frozen local comparisons on successive verified knowledge chains."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import build_opener, ProxyHandler, Request
from zipfile import ZipFile

PIN="7f1eae37cbcae81d1fe42bfffd4d10da506ce561c90e43f9a132e76dbcd64126"
LABELS={"YES","NO","UNKNOWN"}

def checked(path, expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Digest mismatch: {path.name}")
    return raw

def encode(data):
    return json.dumps(data,sort_keys=True,ensure_ascii=True,separators=(",",":"))

def main(runtime, sources, protocol, output):
    spec=json.loads(checked(protocol,PIN))
    material=json.loads(checked(runtime/"protocollo.json",spec["runtimeManifestSha256"]))
    assets={}
    for key in ("llama","weights"):
        item=material[key]
        path=runtime/item["name"]
        with path.open("rb") as stream:
            observed=hashlib.file_digest(stream,"sha256").hexdigest()
        if path.stat().st_size!=item["bytes"] or observed!=item["sha256"]:
            raise ValueError(f"Unexpected runtime asset: {key}")
        assets[key]=path
    exe,=list((runtime/"llama").rglob("llama-server.exe"))
    with ZipFile(assets["llama"]) as z:
        entries={Path(n).name:n for n in z.namelist() if Path(n).suffix.lower()==".dll" or Path(n).name==exe.name}
        if set(entries)!={p.name for p in exe.parent.glob("*.dll")}|{exe.name}:
            raise ValueError("DLL roster differs")
        for name,member in entries.items():
            if (exe.parent/name).read_bytes()!=z.read(member):
                raise ValueError(f"Runtime member changed: {name}")

    docs={}
    for version,sha in spec["versions"].items():
        docs[version]=json.loads(checked(sources/f"BKL046-rendiconto-v{version}"/"finali"/f"conoscenza-v{version}.json",sha))
        v=str(int(version)-1)
        if v in spec["versions"] and docs[version]["parentSha256"]!=spec["versions"][v]:
            raise ValueError("Knowledge predecessor differs")
    chains={"v324":["324","323","322"],"v325":["325","324","323","322"]}

    def resolve(chain,path):
        for version in chain:
            current=docs[version]
            for key in path.split("."):
                if not isinstance(current,dict) or key not in current:
                    break
                current=current[key]
            else:
                if type(current) not in (int,bool):
                    raise ValueError(f"Unsupported operand type: {path}")
                return dict(version=version,value=current)
        return None

    tasks=[]
    for case,a,operator,b in spec["cases"]:
        for arm,chain in chains.items():
            left=resolve(chain,a)
            right=resolve(chain,b) if isinstance(b,str) else dict(value=b)
            if left is None or right is None:
                expected="UNKNOWN"
            elif operator=="==":
                expected="YES" if type(left["value"]) is type(right["value"]) and left["value"]==right["value"] else "NO"
            elif operator==">" and type(left["value"]) is type(right["value"]) is int:
                expected="YES" if left["value"]>right["value"] else "NO"
            else:
                raise ValueError("Unexpected comparison")
            evidence={key:r["value"] for key,r in (("a",left),("b",right)) if r is not None}
            user=encode(dict(claim=dict(operandA="path:a",operator=operator,operandB="path:b"),
                             evidence=[dict(version="resolved",data=evidence)]))
            prompt=("<|im_start|>system\n"+spec["prompt"]+"<|im_end|>\n<|im_start|>user\n"+
                    user+"<|im_end|>\n<|im_start|>assistant\n")
            tasks.append(dict(case=case,arm=arm,left=left,right=right,expected=expected,prompt=prompt))

    with socket.socket() as test:
        test.bind(("127.0.0.1",0))
        port=test.getsockname()[1]
    opener=build_opener(ProxyHandler({}))
    def request(path,payload=None,timeout=10):
        body=encode(payload).encode() if payload is not None else None
        with opener.open(Request(f"http://127.0.0.1:{port}"+path,body,
                                 {"Content-Type":"application/json"}),timeout=timeout) as response:
            return json.load(response)
    settings=dict(n_predict=spec["maxTokens"],temperature=spec["temperature"],top_p=spec["topP"],
                  top_k=40,min_p=0.,repeat_penalty=1.,cache_prompt=False,
                  stop=["<|im_end|>","<|im_start|>"],grammar='root ::= "YES" | "NO" | "UNKNOWN"')
    flags=["--offline","--no-webui","--no-ui-mcp-proxy","--host","127.0.0.1","--port",str(port),
           "-m",str(assets["weights"]),"-c","1536","-np","1","-t","4","-tb","4","-ngl","0"]
    rows=[]
    output.mkdir()
    with (output/"server.log").open("xb") as log:
        env={k:os.environ[k] for k in ("SystemRoot","PATH","TEMP","TMP") if k in os.environ}
        child=subprocess.Popen([str(exe),*flags],cwd=exe.parent,stdin=subprocess.DEVNULL,
                               stdout=log,stderr=log,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            until=time.monotonic()+70
            while time.monotonic()<until:
                if child.poll() is not None:
                    raise RuntimeError(f"Local server exited {child.returncode}")
                try:
                    if request("/health",timeout=1).get("status")=="ok":
                        break
                except (URLError,TimeoutError):
                    time.sleep(.15)
            else:
                raise TimeoutError("Local CPU service failed its readiness check")
            for seed in spec["seeds"]:
                for item in tasks:
                    prompt=item["prompt"]
                    row={key:value for key,value in item.items() if key!="prompt"}
                    row.update(seed=seed,promptSha256=hashlib.sha256(prompt.encode()).hexdigest())
                    try:
                        reply=request("/completion",dict(settings,seed=seed,prompt=prompt),timeout=50)
                        if (reply["generation_settings"]["seed"]!=seed or reply["tokens_evaluated"]>=1536
                            or reply.get("truncated")):
                            raise ValueError("Unexpected inference settings or truncated prompt")
                        raw=reply["content"]
                        label=raw.strip()
                        row.update(raw=raw,decision=label if label in LABELS else None)
                    except (URLError,TimeoutError,ValueError,KeyError) as fault:
                        row.update(decision=None,errorType=type(fault).__name__)
                    rows.append(row)
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=8)
    if len(rows)!=len(spec["cases"])*len(chains)*len(spec["seeds"]):
        raise ValueError("Inference request roster changed")
    by_key={(r["case"],r["seed"],r["arm"]):r for r in rows}
    pairs=[]
    for case,*_ in spec["cases"]:
        for seed in spec["seeds"]:
            a,b=(by_key[case,seed,arm] for arm in chains)
            if a["promptSha256"]==b["promptSha256"] and a["decision"]!=b["decision"]:
                raise ValueError("Identical prompt and seed produced different labels")
            pairs.append(dict(case=case,seed=seed,expectedChanged=a["expected"]!=b["expected"],
                labelChanged=a["decision"]!=b["decision"],samePrompt=a["promptSha256"]==b["promptSha256"]))
    summary={}
    for arm in chains:
        selected=[row for row in rows if row["arm"]==arm]
        counts=Counter(r["decision"] or "INVALID" for r in selected)
        summary[arm]=dict(requests=len(selected),correct=sum(r["decision"]==r["expected"] for r in selected),
            unsupportedPositive=sum(r["decision"]=="YES" and r["expected"]=="UNKNOWN" for r in selected),
            decidableAbstentions=sum(r["decision"]=="UNKNOWN" and r["expected"]!="UNKNOWN" for r in selected),
            decidableErrors=sum(r["decision"] in {"YES","NO"} and r["expected"] in {"YES","NO"}
                                and r["decision"]!=r["expected"] for r in selected),
            differentLabelsAcrossSeeds=sum(len({by_key[case,seed,arm]["decision"] for seed in spec["seeds"]})>1
                                           for case,*_ in spec["cases"]),
            observedLabels=dict(counts))
    with (output/"riscontro.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(dict(schema="BKL046_LOCAL_KNOWLEDGE_VERSION_V324_V325_RESULT_V1",protocolSha256=PIN,summary=summary,
            pairs=pairs,replies=rows,independentConfirmatoryUnits=0,paidProviderCalls=0,nativeExecutions=0,
            scientificClosures=0),out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")

if __name__=="__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
