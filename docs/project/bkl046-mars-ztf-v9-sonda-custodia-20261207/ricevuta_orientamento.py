"""Receive bounded orientation evidence only from the retained native process."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from time import monotonic

from conferma import PIPE_PREFIX,peer_pid,require,wire
from fonte_r4 import from_pairs,identity,open_record,record_identity
from verifica import FIELDS,MODES,OPERATION,verify_observations

SCHEMA="BKL046_ZTF_ORIENTATION_RECEIPT_CHANNEL_V1"
RESULT="orientation-observation.json"
FRAME_CAP=2048
HEX=re.compile(r"[a-f0-9]{64}")


def endpoint_for(nonce):
    require(isinstance(nonce,str) and re.fullmatch(r"[a-f0-9]{32}",nonce),"ZTF_ORIENTATION_CHANNEL_NONCE")
    seed=("BKL046-ZTF-ORIENTATION-RESULT:"+nonce).encode("ascii")
    return PIPE_PREFIX+sha256(seed).hexdigest()[:32]


def serve_orientation(pipe,*,root,scope,admitted,original,read_live,verify_image,script_sha256,max_arcsec,seconds):
    root=Path(root)
    require(scope["operation"]==admitted["operation"]==OPERATION and
        all(scope[k]==admitted[k] for k in ("reservation","session")) and
        root.is_absolute() and root.drive=="O:" and root.name==scope["reservation"] and
        0<seconds<=30 and HEX.fullmatch(script_sha256),"ZTF_ORIENTATION_CHANNEL_CONFIG")
    initial=identity(root,directory=True)
    deadline=monotonic()+seconds
    observed={"schema":"BKL046_ZTF_ORIENTATION_OBSERVATIONS_V1","scope":dict(scope),
              "pid":original.pid,"fields":{}}

    def guard():
        original.check()
        require(monotonic()<deadline and peer_pid(pipe)==original.pid and read_live()==admitted and
                identity(root,directory=True)==initial,"ZTF_ORIENTATION_CHANNEL_PEER")

    def read(seq,kind,fields):
        raw=pipe.read_until(deadline,guard)
        require(len(raw)<=FRAME_CAP,"ZTF_ORIENTATION_CHANNEL_LIMIT")
        frame=json.loads(raw,object_pairs_hook=from_pairs)
        require(type(frame) is dict and set(frame)=={"schema","seq","kind",*fields} and frame["schema"]==SCHEMA and
                type(frame["seq"]) is int and frame["seq"]==seq and frame["kind"]==kind,
                "ZTF_ORIENTATION_CHANNEL_ORDER")
        return raw,frame

    def acknowledge(seq,raw,receipt=None):
        guard()
        row=dict(schema=SCHEMA,seq=seq,requestSha256=sha256(raw).hexdigest())
        if receipt is not None:
            row["receiptSha256"]=receipt
        encoded=wire(row)
        pipe.send_bytes(f"{len(encoded):04x}".encode("ascii")+encoded)

    guard()
    require(original.session==scope["session"] and verify_image(original) is True,"ZTF_ORIENTATION_CHANNEL_IMAGE")
    seq=1
    for field in FIELDS:
        for mode in MODES:
            raw,row=read(seq,"samples",{"field","mode","width","height","input","samples"})
            require(row["field"]==field and row["mode"]==mode,"ZTF_ORIENTATION_CHANNEL_ORDER")
            traits={key:row[key] for key in ("width","height","input")}
            held=observed["fields"].setdefault(field,dict(traits,modes={}))
            require(all(held[key]==value for key,value in traits.items()),"ZTF_ORIENTATION_CHANNEL_FIELD")
            held["modes"][mode]=row["samples"]
            acknowledge(seq,raw)
            seq+=1
    raw,ending=read(seq,"complete",{"scope","pid"})
    require(ending["scope"]==scope and type(ending["pid"]) is int and ending["pid"]==original.pid,
            "ZTF_ORIENTATION_CHANNEL_SCOPE")
    selected=verify_observations(observed,expected_scope=scope,expected_pid=original.pid,max_arcsec=max_arcsec)
    guard()
    require(verify_image(original) is True,"ZTF_ORIENTATION_CHANNEL_IMAGE")
    data=wire(dict(schema="BKL046_ZTF_ORIENTATION_OBSERVATION_RECEIPT_V1",admission=admitted,
                   pid=original.pid,creationFiletime=str(original.creation),scriptSha256=script_sha256,
                   rawObservations=observed,selected=selected))
    target=root/RESULT
    with target.open("xb") as file:
        require(file.write(data)==len(data),"ZTF_ORIENTATION_CHANNEL_WRITE")
        file.flush()
        os.fsync(file.fileno())
    record=identity(target)
    with open_record(target) as file:
        require(file.read(len(data)+1)==data and
                record==identity(target)==record_identity(os.fstat(file.fileno())),"ZTF_ORIENTATION_CHANNEL_READBACK")
    guard()
    receipt=sha256(data).hexdigest()
    acknowledge(seq,raw,receipt)
    return dict(observationSha256=receipt,selected=selected)
