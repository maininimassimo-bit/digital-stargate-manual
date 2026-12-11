"""Bind one reviewed scientific plan to the admitted R4 parent before signing."""
from hashlib import sha256
import json
from pathlib import Path
import re
from uuid import uuid4

from conferma import PIPE_PREFIX,PIN,require,wire
from custodia import write_once
from fonte_r4 import identity,open_record
from pipe_firmatario import verified_scope
from prepara_padre import plan_material
from risolvi_piano import BINDING,DESCRIPTOR,validate_wcs
from vault_dpapi import NODE,NODE_PIN,_bind_vault,primitives,service_token

FIELDS=("Orion","M20")
NONCE=re.compile(r"[a-f0-9]{32}")
LABEL=re.compile(r"[A-Za-z0-9_-]{1,128}")
SCHEMA="BKL046_ZTF_SIGNED_R4_PLAN_V1"


def reviewed_layout(raw,pin):
    require(type(raw) is bytes and 0<len(raw)<=4096 and PIN.fullmatch(pin) and sha256(raw).hexdigest()==pin,
            "ZTF_PLAN_EMIT_LAYOUT_PIN")
    row=json.loads(raw)
    require(type(row) is dict and wire(row)==raw and set(row)=={"schema","descriptorSha256","orientation","profileSlot"} and
            row["schema"]=="BKL046_ZTF_NATIVE_REVIEWED_LAYOUT_V1" and row["descriptorSha256"]==DESCRIPTOR and
            type(row["profileSlot"]) is int and 2<=row["profileSlot"]<=256 and
            set(row["orientation"])==set(FIELDS),"ZTF_PLAN_EMIT_LAYOUT")
    for orientation in row["orientation"].values():
        validate_wcs(orientation)
    return row


def endpoint(label,nonce,admission):
    raw=wire(dict(schema=SCHEMA,role=label,nonce=nonce,admission=admission))
    return PIPE_PREFIX+sha256(raw).hexdigest()[:32]


def plan_binding(*,authority,work,layout_raw,layout_sha256,request=None,nonce=None):
    admitted=verified_scope(authority.read())
    root=Path(work)
    require(root.is_absolute() and root.drive=="O:" and root.resolve(strict=True)==root and
            root.name==admitted["reservation"],"ZTF_PLAN_EMIT_DIRECTORY")
    identity(root,directory=True)
    layout=reviewed_layout(layout_raw,layout_sha256)
    static=json.loads(plan_material()[0])
    nonce=uuid4().hex if nonce is None else nonce
    request=uuid4().hex if request is None else request
    require(isinstance(nonce,str) and NONCE.fullmatch(nonce) and isinstance(request,str) and LABEL.fullmatch(request),
            "ZTF_PLAN_EMIT_REQUEST")
    result=dict(admitted,subjectSha256=static["subjectSha256"],entrySha256=static["entrySha256"],
        descriptorSha256=DESCRIPTOR,request=request,nonce=nonce,workRoot=root.as_posix(),
        profileSlot=layout["profileSlot"],orientation=layout["orientation"],
        endpoint=endpoint("terminal",nonce,admitted),xspdEndpoint=endpoint("xspd",nonce,admitted),
        invocations={name:request+"-"+name.lower() for name in FIELDS})
    require(set(result)==BINDING and all(LABEL.fullmatch(value) for value in result["invocations"].values()) and
            authority.read()==admitted,"ZTF_PLAN_EMIT_BINDING")
    return result


def make_plan_validator(*,authority,work,claim,layout_raw,layout_sha256):
    admitted=verified_scope(authority.read())
    claim=dict(claim)
    require(set(claim)=={"action","claimSha256","sessionNonce"} and claim["action"]=="ACQUIRE" and
            PIN.fullmatch(claim["claimSha256"]) and NONCE.fullmatch(claim["sessionNonce"]),"ZTF_PLAN_EMIT_CLAIM")
    root=Path(work)
    root_pin=identity(root,directory=True)

    def validate(raw):
        require(type(raw) is bytes and 0<len(raw)<=16384,"ZTF_PLAN_EMIT_FRAME")
        row=json.loads(raw)
        require(type(row) is dict and wire(row)==raw and set(row)=={"schema","claimSha256","sessionNonce","binding"} and
                row["schema"]==SCHEMA and all(row[k]==claim[k] for k in ("claimSha256","sessionNonce")),
                "ZTF_PLAN_EMIT_CLAIM")
        expected=plan_binding(authority=authority,work=root,layout_raw=layout_raw,layout_sha256=layout_sha256,
            request=row["binding"]["request"],nonce=row["binding"]["nonce"])
        require(row["binding"]==expected and authority.read()==admitted and identity(root,directory=True)==root_pin,
                "ZTF_PLAN_EMIT_EXACT_BINDING")
        return {"action":"SIGN_PLAN"}
    return validate


def _bind_plan_vault(*,authority,work,claim,layout_raw,layout_sha256,read_sealed,blob_sha256,
                      operator_public,journal,verify_token):
    from threading import Lock

    verify_token()
    validate=make_plan_validator(authority=authority,work=work,claim=claim,
        layout_raw=layout_raw,layout_sha256=layout_sha256)
    directory=Path(journal)
    require(directory.is_absolute() and directory.resolve(strict=True)==directory,
            "ZTF_PLAN_EMIT_JOURNAL")
    journal_pin=identity(directory,directory=True)
    target=directory/f"{claim['sessionNonce']}-plan.json"
    body=None
    lock=Lock()

    def authorized():
        validate(body)
        require(identity(directory,directory=True)==journal_pin,"ZTF_PLAN_EMIT_JOURNAL")
        with open_record(target) as file:
            require(file.read(len(body)+1)==body,"ZTF_PLAN_EMIT_JOURNAL_RECORD")
        return body

    sign=_bind_vault(node=NODE,node_sha256=NODE_PIN,read_sealed=read_sealed,
        blob_sha256=blob_sha256,operator_public=operator_public,read_authorized=authorized,
        verify_token=verify_token,validate=validate,action_order=("SIGN_PLAN",))

    def issue(raw):
        nonlocal body
        require(lock.acquire(blocking=False),"ZTF_PLAN_EMIT_BUSY")
        try:
            validate(raw)
            require(identity(directory,directory=True)==journal_pin,"ZTF_PLAN_EMIT_JOURNAL")
            try:
                write_once(target,raw)
            except FileExistsError as exc:
                raise ValueError("ZTF_PLAN_EMIT_ALREADY_ISSUED") from exc
            body=raw
            authorized()
            return sign(raw)
        finally:
            body=None
            lock.release()
    return issue

def bind_protected_plan_signer(*,authority,work,claim,layout_raw,layout_sha256,
                               read_sealed,blob_sha256,operator_public,journal):
    _,reality,_=primitives()

    def verify():
        service_token("DSGMarsV13Operator",reality)

    return _bind_plan_vault(authority=authority,work=work,claim=claim,
        layout_raw=layout_raw,layout_sha256=layout_sha256,read_sealed=read_sealed,
        blob_sha256=blob_sha256,operator_public=operator_public,journal=journal,verify_token=verify)


def _issue_science_plan(*,authority,work,claim,layout_raw,layout_sha256,read_sealed,blob_sha256,
                      operator_public,journal,issuer_process,configuration,request,nonce):
    """Emit the plan envelope only within a joined, reviewed and provisioned signer."""
    from autorita_delegata import DelegatedAuthority
    from consegna_piano import publish_plan_envelope
    from firma_piano import bind_signed_plan

    binding=plan_binding(authority=authority,work=work,layout_raw=layout_raw,layout_sha256=layout_sha256,
        request=request,nonce=nonce)
    pin=sha256(wire(binding)).hexdigest()
    config=dict(configuration,validatedLaunchBindingSha256=pin)
    signer=bind_protected_plan_signer(authority=authority,work=work,claim=claim,
        layout_raw=layout_raw,layout_sha256=layout_sha256,read_sealed=read_sealed,
        blob_sha256=blob_sha256,operator_public=operator_public,journal=journal)
    issuer=DelegatedAuthority(issuer_process,config,read_live=authority.read,
        original_window=None,verify_exit=None,fetch_packet=None,invocation=None,plan_sign=signer)
    require(issuer.join_claim(binding["reservation"],claim) is True,"ZTF_PLAN_EMIT_JOIN")
    envelope=issuer.issue_plan(binding)
    confirmed,verify=bind_signed_plan(authority=authority,claim=claim,configuration=config,envelope=envelope)
    require(confirmed==binding and verify(binding) is True and issuer.shutdown() is True,"ZTF_PLAN_EMIT_READBACK")
    publish_plan_envelope(envelope=envelope,authority=authority,work=work,claim=claim,configuration=config,
        layout_raw=layout_raw,layout_sha256=layout_sha256,request=request,nonce=nonce)
    return envelope,pin


def issue_science_plan(*,probe_distribution,probe_distribution_sha256,probe_work,probe_policy_raw,probe_policy_sha256,
                       approved_layout_sha256,approved_evidence_sha256,read_sealed,**options):
    """Sign only a layout reproduced from the approved, released orientation run."""
    from orientation_layout import read_native_orientation,reviewed_probe_layout

    def approved():
        return reviewed_probe_layout(lambda:read_native_orientation(distribution=probe_distribution,
            distribution_sha256=probe_distribution_sha256,probe_work=probe_work,policy_raw=probe_policy_raw,
            policy_sha256=probe_policy_sha256),approved_layout_sha256=approved_layout_sha256,
            approved_evidence_sha256=approved_evidence_sha256)

    layout,evidence=approved()
    require(evidence["reservation"]!=options["authority"].read()["reservation"],"ZTF_SCIENCE_ORIENTATION_RESERVATION")

    def read_bound_key():
        require(approved()==(layout,evidence),"ZTF_SCIENCE_ORIENTATION_DRIFT")
        return read_sealed()

    return _issue_science_plan(layout_raw=layout,layout_sha256=approved_layout_sha256,
        read_sealed=read_bound_key,**options)