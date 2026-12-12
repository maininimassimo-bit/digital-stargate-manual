"""Recompute the original-file and XISF binding, then verify the five source signatures."""
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).parent
BINDER=HERE.parent/"BKL051-F06-catena-originali-acquisizione-20261204/lega-originali.py"
BINDER_PIN="eb54a2daa010ff78e3250e45b8cdc5ce0d7240bcb3d8530974871a123bb25668"
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
VERIFIER_PIN="4237c1b3af4a90965527cf9f280990f4e494acc6300756e28dab03cec172003f"

def binding(plan,telemetry,frames,sources):
    raw=BINDER.read_bytes()
    if sha256(raw).hexdigest()!=BINDER_PIN:
        raise ValueError("EVIDENCE_BINDER_PIN")
    scope={"__name__":"pinned_capture_binder","__file__":str(BINDER)}
    exec(compile(raw,str(BINDER),"exec"),scope)
    return scope["check"](plan,telemetry,frames,sources)

def verify(plan,telemetry,frames,sources,trust,trust_pin,signatures,context,node):
    with node.open("rb") as stream:
        if file_digest(stream,"sha256").hexdigest()!=NODE_PIN:
            raise ValueError("EVIDENCE_NODE_PIN")
    verifier=HERE/"verifica-firme.cjs"
    verifier_bytes=verifier.read_bytes()
    if sha256(verifier_bytes).hexdigest()!=VERIFIER_PIN:
        raise ValueError("EVIDENCE_VERIFIER_PIN")
    report=binding(plan,telemetry,frames,sources)
    env={name:value for name,value in os.environ.items() if name.upper() not in ("NODE_OPTIONS","NODE_PATH")}
    parent=Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="DSG-F06-source-verifier-",dir=parent) as directory:
        local=Path(directory)/verifier.name
        with local.open("xb") as file:
            file.write(verifier_bytes)
        answer=subprocess.run([str(node),str(local),context,str(trust),trust_pin,str(signatures)],
                              input=json.dumps(report,separators=(",",":")).encode(),cwd=directory,env=env,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False,timeout=25)
    if answer.returncode:
        raise ValueError(answer.stderr.decode().strip())
    result=json.loads(answer.stdout)
    result["planSha256"]=report["planSha256"]
    result["telemetrySha256"]=report["telemetrySha256"]
    return result

def main():
    if len(sys.argv)!=11:
        raise SystemExit("plan telemetry frames sources trust trust_sha256 signatures context node output")
    plan,telemetry,frames,sources,trust=map(Path,sys.argv[1:6])
    trust_pin,signatures,context,node,output=sys.argv[6:]
    result=verify(plan,telemetry,frames,sources,trust,trust_pin,Path(signatures),context,Path(node))
    with Path(output).open("x",encoding="utf-8",newline="\n") as file:
        file.write(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")

if __name__=="__main__":
    main()

