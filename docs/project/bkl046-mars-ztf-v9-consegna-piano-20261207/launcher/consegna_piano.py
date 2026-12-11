"""Publish and independently verify the signed plan in the admitted work directory."""
from base64 import b64decode,b64encode
from hashlib import sha256
import json
import os
from pathlib import Path

from conferma import PIN,require,wire
from custodia import write_once
from emetti_piano import plan_binding
from firma_piano import bind_signed_plan
from fonte_r4 import from_pairs,identity,open_record,record_identity
from pipe_firmatario import verified_scope

LEAF="signed-plan-envelope.json"
SCHEMA="BKL046_ZTF_SIGNED_PLAN_DELIVERY_V1"
CAP=40*1024


def _check(*,work,authority,claim,configuration,layout_raw,layout_sha256,request,nonce):
    admitted=verified_scope(authority.read())
    root=Path(work)
    binding=plan_binding(authority=authority,work=root,layout_raw=layout_raw,layout_sha256=layout_sha256,
        request=request,nonce=nonce)
    root_pin=identity(root,directory=True)
    expected=sha256(wire(binding)).hexdigest()
    prior=configuration.get("validatedLaunchBindingSha256")
    require(prior is None or prior==expected,"ZTF_PLAN_DELIVERY_CONFIGURATION")
    config=dict(configuration,validatedLaunchBindingSha256=expected)

    def guard():
        require(authority.read()==admitted and identity(root,directory=True)==root_pin,"ZTF_PLAN_DELIVERY_CUSTODY")

    def verify(envelope):
        guard()
        verified,reader=bind_signed_plan(authority=authority,claim=claim,configuration=config,envelope=envelope)
        require(verified==binding and reader(binding) is True,"ZTF_PLAN_DELIVERY_BINDING")
        guard()
        return verified,reader

    return binding,expected,config,root/LEAF,guard,verify


def _open(target):
    before=identity(target)
    with open_record(target) as stream:
        raw=stream.read(CAP+1)
        require(0<len(raw)<=CAP and record_identity(os.fstat(stream.fileno()))==before==identity(target),
                "ZTF_PLAN_DELIVERY_READBACK")
    return raw,before


def publish_plan_envelope(*,envelope,**options):
    _,expected,_,target,guard,verify=_check(**options)
    verify(envelope)
    raw=wire(dict(schema=SCHEMA,bindingSha256=expected,envelope=b64encode(envelope).decode("ascii")))
    require(0<len(raw)<=CAP,"ZTF_PLAN_DELIVERY_SIZE")
    guard()
    try:
        write_once(target,raw)
    except FileExistsError as exc:
        raise ValueError("ZTF_PLAN_DELIVERY_EXISTS") from exc
    require(_open(target)[0]==raw,"ZTF_PLAN_DELIVERY_READBACK")
    guard()
    return sha256(raw).hexdigest()


def read_delivered_plan(**options):
    _,expected,config,target,guard,verify=_check(**options)
    guard()
    raw,initial=_open(target)
    row=json.loads(raw,object_pairs_hook=from_pairs)
    require(type(row) is dict and wire(row)==raw and set(row)=={"schema","bindingSha256","envelope"} and
            row["schema"]==SCHEMA and isinstance(row["bindingSha256"],str) and
            PIN.fullmatch(row["bindingSha256"]) and row["bindingSha256"]==expected,"ZTF_PLAN_DELIVERY_FRAME")
    require(isinstance(row["envelope"],str),"ZTF_PLAN_DELIVERY_FRAME")
    envelope=b64decode(row["envelope"],validate=True)
    require(b64encode(envelope).decode("ascii")==row["envelope"],"ZTF_PLAN_DELIVERY_FRAME")
    binding,verify_signed=verify(envelope)
    require(_open(target)==(raw,initial),"ZTF_PLAN_DELIVERY_READBACK")
    guard()

    def verify_current(candidate):
        guard()
        return verify_signed(candidate) is True and _open(target)==(raw,initial)

    return dict(binding),verify_current,config
