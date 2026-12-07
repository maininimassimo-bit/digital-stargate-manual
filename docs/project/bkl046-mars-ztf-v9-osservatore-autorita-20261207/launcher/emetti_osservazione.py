"""Sign an observation only after independent evidence matches the pending permit."""
from base64 import b64encode
from hashlib import sha256
from threading import Lock

from conferma import require,wire
from pipe_firmatario import verified_scope
from vault_dpapi import EXTRA,utc_ms,validate_body

ADMISSION_KEYS=("operation","reservation","session")
SCOPE_KEYS={"sessionNonce","operatorGrantSha256"}
TIMING_KEYS={"notBeforeMs","expiresAtMs","schema",*SCOPE_KEYS}
EVIDENCE_FIELDS={
    "START_NATIVE":{"action",*ADMISSION_KEYS,"slot","bindingSha256",*EXTRA["START_NATIVE"]},
    "CLOSE_NATURAL":{"action",*ADMISSION_KEYS,"slot","bindingSha256",*EXTRA["CLOSE_NATURAL"]},
}


def bind_interactive_observer(*,scope,read_live,read_start,read_close,sign):
    """The evidence readers take no proposed permit data."""
    scope=dict(scope)
    live_scope=verified_scope({k:v for k,v in scope.items() if k not in SCOPE_KEYS})
    require(SCOPE_KEYS<=scope.keys() and all(callable(func) for func in (read_live,read_start,read_close,sign)),
            "ZTF_OBSERVER_ISSUE_CONFIG")
    stage=0
    failed=False
    lock=Lock()

    def guard():
        require(read_live()==live_scope,"ZTF_OBSERVER_ISSUE_ADMISSION")

    def snapshot(reader,action,fields):
        guard()
        recorded=reader()
        require(type(recorded) is dict and set(recorded)==EVIDENCE_FIELDS[action] and
            wire(recorded)==wire(fields),"ZTF_OBSERVER_ISSUE_EVIDENCE")
        guard()

    def observe(raw):
        nonlocal stage,failed
        require(lock.acquire(blocking=False),"ZTF_OBSERVER_ISSUE_BUSY")
        try:
            require(not failed and stage<2,"ZTF_OBSERVER_ISSUE_ORDER")
            body=validate_body(raw)
            action=("START_NATIVE","CLOSE_NATURAL")[stage]
            require(body["action"]==action and all(body[key]==scope[key] for key in (*ADMISSION_KEYS,*SCOPE_KEYS)),
                    "ZTF_OBSERVER_ISSUE_SCOPE")
            expected={k:v for k,v in body.items() if k not in TIMING_KEYS}
            reader=(read_start,read_close)[stage]
            snapshot(reader,action,expected)
            now=utc_ms()
            expires=min(now+5000,body["expiresAtMs"])
            require(now<expires,"ZTF_OBSERVER_ISSUE_TIME")
            record=dict(schema="BKL046_ZTF_V9_PERMIT_OBSERVATION_V1",scope=scope,
                pendingPermit=b64encode(raw).decode("ascii"),pendingPermitSha256=sha256(raw).hexdigest(),
                observedAtMs=now,validUntilMs=expires)
            signature=sign(wire(record))
            require(type(signature) is bytes and len(signature)==64,"ZTF_OBSERVER_ISSUE_SIGNATURE")
            snapshot(reader,action,expected)
            require(now<=utc_ms()<expires,"ZTF_OBSERVER_ISSUE_TIME")
            stage+=1
            return wire(dict(body=record,signature=b64encode(signature).decode("ascii")))
        except BaseException:
            failed=True
            raise
        finally:
            lock.release()
    return observe
