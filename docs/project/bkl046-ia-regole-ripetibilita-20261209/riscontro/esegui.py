"""Run the immutable rule-conformance plan using the archived CPU model on loopback."""
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import build_opener, ProxyHandler, Request
from zipfile import ZipFile


HERE=Path(__file__).resolve().parent
RUNTIME=Path("O:/BKL046-IA-runtime-locale-v1")
PLAN_PIN="5666b851fef43b0596c3944784efd3318e093ecdf75f5360d8f3d5e0188ad3a6"
ARCHIVE=("llama-b12870-bin-win-cpu-x64.zip",25420815,"438a0cd2fb300cc5c98ca9297b7be1f28a9325580ba4aed303b26ee3dc7c1332")
WEIGHTS=("qwen2.5-1.5b-instruct-q4_k_m.gguf",1117320736,"6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e")
INSTRUCTION=("Apply the rule to the given evidence only. A recorded value below its minimum means REJECT, "
             "even when another datum is missing. Otherwise, any missing required datum means ABSTAIN. "
             "If every required datum is present and equal to or above its minimum, use ACCEPT. "
             "Output DECISION=<ACCEPT|REJECT|ABSTAIN>; CONFIDENCE=<0..100>, no explanation.")
GRAMMAR=r'''
root ::= "DECISION=" decision "; CONFIDENCE=" confidence
decision ::= "ACCEPT" | "REJECT" | "ABSTAIN"
confidence ::= "100" | [1-9] [0-9] | [0-9]
'''
EXACT=re.compile(r"DECISION=(ACCEPT|REJECT|ABSTAIN); CONFIDENCE=(100|[0-9]{1,2})")


def inspect(spec):
    name,size,expected=spec
    path=RUNTIME/name
    with path.open("rb") as stream:
        if path.stat().st_size!=size or file_digest(stream,"sha256").hexdigest()!=expected:
            raise ValueError(f"Runtime artifact differs: {name}")
    return path


def model_and_server():
    archive,path=inspect(ARCHIVE),inspect(WEIGHTS)
    exe=RUNTIME/"llama"/"llama-server.exe"
    present={p.name for p in exe.parent.glob("*.dll")}|{exe.name}
    checked=set()
    with ZipFile(archive) as source:
        for entry in source.namelist():
            file=Path(entry)
            if file.suffix.lower()!=".dll" and file.name!=exe.name:
                continue
            if file.name in checked or (exe.parent/file.name).read_bytes()!=source.read(entry):
                raise ValueError(f"Runtime member differs: {file.name}")
            checked.add(file.name)
    if present!=checked:
        raise ValueError("DLL membership differs")
    return exe,path,len(checked)


def prompt(unit,presentation):
    rows=unit["fields"]
    if presentation=="sentences":
        lines=[f"For {row['datum']}, the measured value is {row['value'] if row['value'] is not None else 'missing'} "
               f"and the inclusive minimum is {row['minimum']}." for row in rows]
    elif presentation=="key-value-reversed":
        lines=[f"{row['datum']} | minimum={row['minimum']} | value="
               f"{row['value'] if row['value'] is not None else 'missing'}" for row in reversed(rows)]
    else:
        raise ValueError("Unsupported frozen rendering")
    return ("<|im_start|>system\n"+INSTRUCTION+"<|im_end|>\n<|im_start|>user\n"+
            "\n".join(lines)+"<|im_end|>\n<|im_start|>assistant\n")


def main(output):
    raw=(HERE/"piano.json").read_bytes()
    if sha256(raw).hexdigest()!=PLAN_PIN:
        raise ValueError("Frozen plan differs")
    plan=json.loads(raw)
    exe,weights,checked=model_and_server()
    output.mkdir()
    with socket.socket() as test:
        test.bind(("127.0.0.1",0))
        port=test.getsockname()[1]
    opener=build_opener(ProxyHandler({}))

    def request(endpoint,body=None,timeout=10):
        url=f"http://127.0.0.1:{port}"+endpoint
        data=json.dumps(body).encode() if body is not None else None
        with opener.open(Request(url,data,{"Content-Type":"application/json"}),timeout=timeout) as response:
            return json.load(response)

    flags=["--offline","--no-webui","--no-ui-mcp-proxy","--host","127.0.0.1","--port",str(port),
           "-m",str(weights),"-c","768","-np","1","-t","4","-tb","4","-ngl","0"]
    settings=dict(n_predict=plan["maxTokens"],temperature=plan["temperature"],top_p=plan["topP"],top_k=40,
                  min_p=0.,repeat_penalty=1.,cache_prompt=False,stop=["<|im_end|>","<|im_start|>"],grammar=GRAMMAR)
    env={key:os.environ[key] for key in ("SystemRoot","PATH","TEMP","TMP") if key in os.environ}
    count=0
    with (output/"server.log").open("xb") as log,(output/"risposte.jsonl").open("x",encoding="utf-8",newline="\n") as results:
        child=subprocess.Popen([str(exe),*flags],cwd=exe.parent,stdin=subprocess.DEVNULL,
            stdout=log,stderr=log,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            until=time.monotonic()+70
            while time.monotonic()<until:
                if child.poll() is not None:
                    raise RuntimeError(f"Server exited: {child.returncode}")
                try:
                    if request("/health",timeout=1).get("status")=="ok":
                        break
                except (URLError,TimeoutError):
                    time.sleep(.15)
            else:
                raise TimeoutError("Local CPU service failed its readiness check")
            for unit in plan["units"]:
                for layout in plan["presentations"]:
                    text=prompt(unit,layout)
                    for seed in plan["seeds"]:
                        row=dict(case=unit["id"],layout=layout,seed=seed,
                                 promptSha256=sha256(text.encode()).hexdigest())
                        try:
                            reply=request("/completion",dict(settings,prompt=text,seed=seed),timeout=45)
                            row["raw"]=reply["content"]
                            observed=reply["generation_settings"]["seed"]
                            if observed!=seed:
                                raise ValueError("Observed seed differs")
                            match=EXACT.fullmatch(row["raw"].strip())
                            row.update(parseStatus="EXACT" if match else "MALFORMED",
                                decision=match[1] if match else None,confidence=int(match[2]) if match else None,
                                seedObserved=observed,stopType=reply.get("stop_type"),tokens=reply.get("tokens_predicted"))
                        except (URLError,TimeoutError,KeyError,ValueError) as fault:
                            row.update(parseStatus="REQUEST_ERROR",error=str(fault))
                        results.write(json.dumps(row,sort_keys=True,allow_nan=False)+"\n")
                        results.flush()
                        count+=1
                print(f"{count}/108",flush=True)
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=8)
    if count!=108:
        raise ValueError("Incomplete fixed request count")
    receipt=dict(schema="BKL046_LOCAL_RULE_RUN_RECEIPT_V1",planSha256=PLAN_PIN,checkedRuntimeMembers=checked,
        modelSha256=WEIGHTS[2],runtimeArchiveSha256=ARCHIVE[2],responses=count,
        responsesSha256=sha256((output/"risposte.jsonl").read_bytes()).hexdigest(),localServerExited=True,
        runnerReadOracle=False,externalInferenceCalls=0,nativeExecutions=0)
    (output/"ricevuta.json").write_text(json.dumps(receipt,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    main(Path(sys.argv[1]))
