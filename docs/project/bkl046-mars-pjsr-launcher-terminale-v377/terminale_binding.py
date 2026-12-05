"""Bind a close proposal to fresh terminal evidence and preserve a verifiable receipt."""
from hashlib import sha256
import json
from pathlib import Path
import os

ROOT=Path(__file__).parent.parent
PROOF=ROOT/"BKL046-MARS-PJSR-fine-script-v365/terminale.py"
PROOF_PIN="22741d3e1dc93c42f2be77545d738a0f915cae5d84dfde14867a41be0d010d3d"


def canonical(data):
    return json.dumps(data,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")


def proof_module():
    raw=PROOF.read_bytes()
    if sha256(raw).hexdigest()!=PROOF_PIN:
        raise ValueError("PJSR_TERMINAL_PROOF_PIN")
    module={}
    exec(compile(raw,str(PROOF),"exec"),module)
    return module


def bind_terminal(folder,scope,frame_sha256,window,*,revalidate,observe,observe_again):
    """Produce terminal evidence, and require the same fresh facts again at dispatch."""
    if not folder.is_absolute() or folder.name!=scope["reservation"]:
        raise ValueError("PJSR_TERMINAL_RECEIPT_PATH")
    proof=proof_module()["read_terminal"]
    record=proof(scope,frame_sha256,window,revalidate=revalidate,observe=observe)
    if record["reservation"]!=scope["reservation"] or record["request"]!=scope["request"]:
        raise ValueError("PJSR_TERMINAL_RECEIPT_SCOPE")
    raw=canonical(record)
    file=folder/"terminal-evidence.json"
    with file.open("xb") as stream:
        if stream.write(raw)!=len(raw):
            raise ValueError("PJSR_TERMINAL_RECEIPT_WRITE")
        stream.flush()
        os.fsync(stream.fileno())
    if file.read_bytes()!=raw:
        raise ValueError("PJSR_TERMINAL_RECEIPT_READBACK")
    digest=sha256(raw).hexdigest()

    def before_close():
        current=proof(scope,frame_sha256,window,revalidate=revalidate,observe=observe_again)
        if canonical(current)!=raw or file.read_bytes()!=raw:
            raise ValueError("PJSR_TERMINAL_RECEIPT_CHANGED")
        return window

    return {"terminalEvidenceSha256":digest,"window":dict(window)},before_close
