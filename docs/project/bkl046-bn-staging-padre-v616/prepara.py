"""Verify the R4 parent binding and stage a single immutable PJSR input set."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import stat
from types import ModuleType
from uuid import UUID

RENDER_PIN = "7bffaa06e00d71c6bdfa121c052a1184bba6b5add45f3b05c906b23cf147b54e"
TEMPLATE_PIN = "e68f7038c3521ebd602f9e5f8df0f94415445d67b14b0472637b3c7111a36dbc"
BODY_PIN = "24f115479aed2812437d5148824090f680d482b6a95a98b62fd4defe5f034ee2"
MATRIX_PIN = "eddda02d9a071707cc9da028b7fb3c52101e1c5587da615b98d69019cea10144"
HEX = re.compile(r"[a-f0-9]{64}")
FRAME_KEYS = {"protocol","operation","reservation","requestSha256","pid","callerPid",
              "creationFiletime","activeSha256","originalSha256"}
ACTIVE_KEYS = {"protocol","milestone","operation","reservation","coordinatorPid","startedUTC"}

def demand(condition, code):
    if not condition:
        raise ValueError(code)

def digest(raw):
    return sha256(raw).hexdigest()

def object_value(raw):
    def pairs(items):
        row = dict(items)
        demand(len(row)==len(items),"R4_DUPLICATE_KEY")
        return row
    row = json.loads(raw,object_pairs_hook=pairs)
    demand(type(row) is dict,"R4_OBJECT_REQUIRED")
    return row

def read(path, limit, pin=None):
    info = path.lstat()
    demand(stat.S_ISREG(info.st_mode) and not getattr(info,"st_file_attributes",0)&0x400,
           "UNEXPECTED_STAGE_INPUT_TYPE")
    with path.open("rb") as stream:
        raw = stream.read(limit+1)
    demand(0<len(raw)<=limit,"STAGE_INPUT_SIZE")
    if pin:
        demand(digest(raw)==pin,"STAGE_INPUT_DIGEST_CHANGED")
    return raw

def prepare_message(raw, expected, own, record_bytes):
    demand(len(raw)<=1024 and raw.endswith(b"\n") and raw.count(b"\n")==1,"PARENT_FRAME_INVALID")
    frame = object_value(raw)
    demand(set(frame)==FRAME_KEYS and frame["protocol"]=="BKL046_BN_PARENT_BARRIER_V1",
           "PARENT_PROTOCOL_INVALID")
    operation, reservation = frame["operation"], frame["reservation"]
    demand(re.fullmatch(r"[a-f0-9]{32}",operation) is not None
           and str(UUID(reservation))==reservation
           and all(HEX.fullmatch(frame[name]) for name in ("requestSha256","activeSha256","originalSha256")),
           "PARENT_SCOPE_INVALID")
    demand((operation,frame["requestSha256"])==(expected["operation"],expected["requestSha256"]),
           "REVIEWED_REQUEST_MISMATCH")
    demand(all(type(frame[name]) is int and frame[name]>0 for name in ("pid","callerPid"))
           and re.fullmatch(r"[1-9][0-9]{16,18}",frame["creationFiletime"]) is not None
           and {name:frame[name] for name in ("pid","callerPid","creationFiletime")}==own,
           "PARENT_SELF_IDENTITY_MISMATCH")
    active_raw, acquired_raw, original_raw, release_exists = record_bytes
    demand(not release_exists and active_raw==acquired_raw and digest(active_raw)==frame["activeSha256"]
           and digest(original_raw)==frame["originalSha256"],"R4_ACTIVE_OR_ORIGINAL_CHANGED")
    active, original = object_value(active_raw),object_value(original_raw)
    demand(set(active)==ACTIVE_KEYS and active["protocol"]=="DSG_PI_SERIAL_V1"
           and active["milestone"]=="BKL-046" and active["operation"]==operation
           and active["reservation"]==reservation and type(active["coordinatorPid"]) is int
           and active["coordinatorPid"]>0 and active["coordinatorPid"] not in (own["pid"],own["callerPid"]),
           "R4_ACTIVE_SCOPE_MISMATCH")
    demand(set(original)==set(own) and type(original["creationFiletime"]) is int
           and type(original["pid"]) is int and type(original["callerPid"]) is int
           and {**original,"creationFiletime":str(original["creationFiletime"])}==own,
           "R4_ORIGINAL_SCOPE_MISMATCH")
    return frame

def checked_payload(root, scope, nonce):
    demand(HEX.fullmatch(nonce) is not None,"STAGE_NONCE_INVALID")
    render = ModuleType("pjsr_renderer")
    raw = read(root/"BKL046-BN-capacita-v614/genera.py",64<<10,RENDER_PIN)
    exec(compile(raw,"pjsr_renderer","exec"),render.__dict__)
    template = read(root/"BKL046-BN-ingresso-PJSR-v609/ingresso.js",64<<10,TEMPLATE_PIN)
    body = read(root/"BKL046-BN-cattura-candidata-v594/cattura.js",64<<10,BODY_PIN)
    fields = ("operation","reservation","requestSha256","activeSha256","originalSha256","pid",
              "callerPid","creationFiletime")
    binding = {"schema":"BKL046-BN-PJSR-binding-v1","milestone":"BKL-046",
               **{name:scope[name] for name in fields},"nonce":nonce}
    binding_raw = (json.dumps(binding,sort_keys=True,separators=(",",":"))+"\n").encode()
    return {"admission-binding.json":binding_raw,
            "matrix.json":read(root/"BKL046-BN-passaggio-build-v592/matrice-prova.json",128<<10,MATRIX_PIN),
            "capture-entry.js":render.render(template,body,binding_raw)}

def stage(directory, payload):
    demand(set(payload)=={"admission-binding.json","matrix.json","capture-entry.js"},"STAGE_INVENTORY_INVALID")
    directory.mkdir()
    (directory/"capture").mkdir()
    pins = {}
    for filename, raw in payload.items():
        dest = directory/filename
        with dest.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        pins[filename] = digest(raw)
        demand(read(dest,128<<10)==raw,"STAGE_READBACK_CHANGED")
    return pins
