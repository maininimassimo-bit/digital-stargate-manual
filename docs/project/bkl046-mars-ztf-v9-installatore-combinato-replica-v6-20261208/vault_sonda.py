"""Sign orientation permits only after a distinct, exact, bounded observation."""
from base64 import b64encode
from hashlib import file_digest,sha256
import json
from pathlib import Path
import subprocess
from threading import Lock

from conferma import PIN,require,wire
from fonte_r4 import from_pairs,identity,open_record
from verifica import OPERATION
from vault_dpapi import NODE,NODE_PIN,_bind_vault,primitives,service_token,utc_ms

ACTIONS=("START_ORIENTATION_PROBE","CLOSE_ORIENTATION_PROBE","RELEASE_ORIENTATION_PROBE")
VERIFIER=Path(__file__).with_name("verifica-osservazione-sonda.cjs")
VERIFIER_PIN="103f01498d6de084b76d3eff0c801e242268880ceb980baee48091153a09047c"


def bind_vault(*,scope,claim,grant_sha256,read_live,request_observation,observer_public,observer_sha256,
               read_sealed,blob_sha256,operator_public,verify_token,trace=None):
    scope=dict(scope)
    claim=dict(claim)
    require(scope["operation"]==OPERATION and set(claim)=={"action","claimSha256","sessionNonce"} and
            claim["action"]=="ACQUIRE" and PIN.fullmatch(claim["claimSha256"]) and PIN.fullmatch(grant_sha256)
            and PIN.fullmatch(observer_sha256) and callable(request_observation),"ZTF_PROBE_VAULT_CONFIG")
    verify_token()
    phase=0
    fenced=False
    pending=None
    check_index=0
    lock=Lock()

    def mark(event):
        if trace is not None:
            trace(phase, check_index, event)

    def guard():
        require(read_live()==scope,"ZTF_PROBE_VAULT_ADMISSION")

    def validate(raw):
        require(type(raw) is bytes and 0<len(raw)<=4096,"ZTF_PROBE_VAULT_INPUT")
        row=json.loads(raw,object_pairs_hook=from_pairs)
        require(type(row) is dict and wire(row)==raw and
                set(row)=={"schema","request","claimSha256","sessionNonce","grantSha256","notBeforeMs","expiresAtMs"} and
                row["schema"]=="ZTF_ORIENTATION_ACTION_PERMIT_V1" and row["claimSha256"]==claim["claimSha256"] and
                row["sessionNonce"]==claim["sessionNonce"] and row["grantSha256"]==grant_sha256,
                "ZTF_PROBE_VAULT_SCOPE")
        request=row["request"]
        require(type(request) is dict and phase<len(ACTIONS) and request["action"]==ACTIONS[phase] and
                request["reservation"]==scope["reservation"] and
                request["claimSha256"]==claim["claimSha256"] and
                (request["action"]==ACTIONS[-1] or request["operation"]==OPERATION and request["session"]==scope["session"]),
                "ZTF_PROBE_VAULT_ACTION")
        start,end=row["notBeforeMs"],row["expiresAtMs"]
        require(type(start) is int and type(end) is int and 0<start<=utc_ms()<end and end-start<=10000,
                "ZTF_PROBE_VAULT_TIME")
        guard()
        return request

    def verify_observed():
        nonlocal check_index
        check_index+=1
        mark('verify_enter')
        require(pending is not None,"ZTF_PROBE_VAULT_PENDING")
        raw,packet=pending
        validate(raw)
        request=wire(dict(observerPublic=observer_public,observerSha256=observer_sha256,operatorPublic=operator_public,
            requestSha256=sha256(raw).hexdigest(),admission=scope,claim=claim,packet=b64encode(packet).decode("ascii")))
        mark('pin_enter')
        pins={path:identity(path) for path in (NODE,VERIFIER)}
        with open_record(NODE) as executable,open_record(VERIFIER) as verifier:
            require(file_digest(executable,"sha256").hexdigest()==NODE_PIN and
                file_digest(verifier,"sha256").hexdigest()==VERIFIER_PIN and
                all(identity(path)==old for path,old in pins.items()),"ZTF_PROBE_VAULT_OBSERVER_PIN")
            mark('node_enter')
            result=subprocess.run([str(NODE),str(VERIFIER)],input=request,capture_output=True,timeout=3,
                creationflags=subprocess.CREATE_NO_WINDOW)
            require(all(identity(path)==old for path,old in pins.items()),"ZTF_PROBE_VAULT_OBSERVER_PIN")
        require(not result.stderr and 0<len(result.stdout)<=1024,"ZTF_PROBE_VAULT_OBSERVER_REPLY")
        answer=json.loads(result.stdout)
        mark("node_time_refused" if answer.get("reason")=="ZTF_PROBE_OBSERVER_TIME" else
             "node_pass" if result.returncode==0 and answer.get("verified") is True else "node_other_refused")
        require(result.returncode==0 and answer["verified"] is True,answer.get("reason","ZTF_PROBE_VAULT_OBSERVER_REFUSED"))
        guard()
        return raw

    protect=_bind_vault(node=NODE,node_sha256=NODE_PIN,blob_sha256=blob_sha256,operator_public=operator_public,
        read_sealed=read_sealed,read_authorized=verify_observed,verify_token=verify_token,
        validate=validate,action_order=ACTIONS)

    def issue(raw):
        nonlocal pending,phase,fenced,check_index
        require(lock.acquire(blocking=False),"ZTF_PROBE_VAULT_BUSY")
        try:
            require(not fenced,"ZTF_PROBE_VAULT_FENCED")
            check_index=0
            mark('issue_enter')
            validate(raw)
            mark('observer_enter')
            packet=request_observation(bytes(raw))
            mark('observer_return')
            require(type(packet) is bytes and 0<len(packet)<=8192,"ZTF_PROBE_VAULT_PACKET")
            pending=(raw,packet)
            signature=protect(raw)
            mark('issue_pass')
            phase+=1
            return signature
        except BaseException:
            fenced=True
            raise
        finally:
            pending=None
            lock.release()
    return issue


def bind_service_probe_vault(**options):
    _,reality,_=primitives()

    def verify():
        service_token("DSGMarsV13Operator",reality)

    return bind_vault(**options,verify_token=verify)
