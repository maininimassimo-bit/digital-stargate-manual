"""Render one no-data PJSR witness for an externally verified R4 reservation."""
from hashlib import sha256
import json
from pathlib import Path
import re
from uuid import UUID

HERE=Path(__file__).parent
PLAN="bbc407edd5284d4b74b8ed7347ff87e9f0876b585218f4cfce19a7fba65b0a84"
TEMPLATE=HERE.parent/"BKL046-MARS-DECam-trasporto-Qt-v349/testimone-pjsr.js"
HEX=re.compile("[a-f0-9]{64}")

def require(value,error):
    if not value:
        raise ValueError(error)
def digest(raw):
    return sha256(raw).hexdigest()
def encode(row):
    return json.dumps(row,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def fixed_plan():
    raw=(HERE/"piano.json").read_bytes()
    require(digest(raw)==PLAN,"WITNESS_PLAN_PIN")
    return json.loads(raw)
def render(scope, grant, *, verified_admission):
    plan=fixed_plan()
    require(callable(verified_admission),"WITNESS_AUTHORITY_REQUIRED")
    require(type(scope) is dict and set(scope)=={"operation","reservation","session","request","nonce","descriptorSha256"},
            "WITNESS_SCOPE_SHAPE")
    require(scope["operation"]==plan["operation"] and scope["descriptorSha256"]==PLAN and
            str(UUID(scope["reservation"]))==scope["reservation"] and
            type(scope["session"]) is int and scope["session"]>0 and
            re.fullmatch("[a-f0-9]{32}",scope["request"]) and re.fullmatch("[a-f0-9]{32}",scope["nonce"]),
            "WITNESS_SCOPE")
    frozen=dict(scope)
    require(type(grant) is dict and grant["milestone"]=="BKL-046" and
            grant["operation"]==frozen["operation"] and grant["reservation"]==frozen["reservation"] and
            HEX.fullmatch(grant["activeSha256"]) and HEX.fullmatch(grant["originalSha256"]),
            "WITNESS_GRANT_SCOPE")
    require(verified_admission(dict(frozen),dict(grant)) is True,"WITNESS_ADMISSION")
    endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+frozen["nonce"]
    intentHash=digest(encode({"fixed":plan["witnessLabel"],"scope":frozen,"grant":grant}))
    expected=dict(frozen,field="Witness",invocation="pipe-witness-v351",sequence=1,
                  schema="BKL046_MARS_PJSR_WITNESS_FRAME_V1",replySha256=intentHash)
    frame=encode(expected)
    source=TEMPLATE.read_bytes()
    require(digest(source)==plan["witnessTemplateSha256"] and source.startswith(b"#engine v8\n"),"WITNESS_TEMPLATE")
    invocation="\nsendDecamPipeWitness("+json.dumps(endpoint)+","+json.dumps(frame.decode("ascii"))+");\n"
    emitted=source+invocation.encode("ascii")
    return {"script":emitted,"scriptSha256":digest(emitted),"endpoint":endpoint,"frame":frame,
            "frameSha256":digest(frame),"intentSha256":intentHash,"planSha256":PLAN}