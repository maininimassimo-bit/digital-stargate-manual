"""Sign a short observation only after independently reconstructing the request."""
from base64 import b64encode
from hashlib import sha256
import json
from threading import Lock

from conferma import require,wire
from fonte_r4 import from_pairs
from vault_dpapi import utc_ms
from vault_sonda import ACTIONS


def bind_probe_observer(*,scope,claim,read_live,read_start,read_close,read_release,sign):
    scope=dict(scope)
    claim=dict(claim)
    sources=(read_start,read_close,read_release)
    require(all(callable(callback) for callback in (*sources,read_live,sign)),"ZTF_PROBE_OBSERVER_CONFIG")
    phase=0
    failed=False
    lock=Lock()

    def compare(request):
        require(read_live()==scope and wire(sources[phase]())==wire(request) and read_live()==scope,
                "ZTF_PROBE_OBSERVER_EVIDENCE")

    def observe(raw):
        nonlocal phase,failed
        require(lock.acquire(blocking=False),"ZTF_PROBE_OBSERVER_BUSY")
        try:
            require(not failed and phase<len(ACTIONS) and type(raw) is bytes and 0<len(raw)<=4096,
                    "ZTF_PROBE_OBSERVER_ORDER")
            envelope=json.loads(raw,object_pairs_hook=from_pairs)
            require(type(envelope) is dict and wire(envelope)==raw and
                envelope["schema"]=="ZTF_ORIENTATION_ACTION_PERMIT_V1" and
                envelope["claimSha256"]==claim["claimSha256"] and envelope["sessionNonce"]==claim["sessionNonce"] and
                envelope["request"]["action"]==ACTIONS[phase],"ZTF_PROBE_OBSERVER_REQUEST")
            request=envelope["request"]
            compare(request)
            now=utc_ms()
            # Negative fixture only: make CLOSE stale before the transport deadline.
            ttl=1500 if request["action"]=="CLOSE_ORIENTATION_PROBE" else 5000
            expires=min(now+ttl,envelope["expiresAtMs"])
            require(envelope["notBeforeMs"]<=now<expires,"ZTF_PROBE_OBSERVER_TIME")
            body=dict(schema="BKL046_ZTF_ORIENTATION_OBSERVER_PERMIT_V1",admission=scope,claim=claim,
                requestSha256=sha256(raw).hexdigest(),observedAtMs=now,expiresAtMs=expires)
            signature=sign(wire(body))
            require(type(signature) is bytes and len(signature)==64,"ZTF_PROBE_OBSERVER_SIGNATURE")
            compare(request)
            require(now<=utc_ms()<expires,"ZTF_PROBE_OBSERVER_TIME")
            phase+=1
            return wire(dict(body=body,signature=b64encode(signature).decode("ascii")))
        except BaseException:
            failed=True
            raise
        finally:
            lock.release()
    return observe


def bind_live_probe_observer(*, evidence, read_start, sign):
    """Use one independent evidence reader throughout the signed probe sequence."""
    from permessi_sonda import release_request

    return bind_probe_observer(scope=evidence.admitted,claim=evidence.claim,read_live=evidence.read_live,
        read_start=read_start,read_close=evidence.read_close,
        read_release=lambda: release_request(evidence.read_release()),sign=sign)
