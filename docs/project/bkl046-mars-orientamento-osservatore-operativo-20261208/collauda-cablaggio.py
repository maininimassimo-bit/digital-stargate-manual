"""Exercise the observer composition with isolated evidence and signer stand-ins."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from uuid import uuid4

here = Path(__file__).parent
repo = here.parent
probe = Path("O:/BKL046-MARS-ZTF-V9-Orientation-Plan-Bridge-20261207/probe")
sys.path[:0] = [str(here), str(repo/"BKL046-MARS-ZTF-V9-Consegna-SCM-20261208"),
                str(repo/"BKL046-MARS-ZTF-V9-Ingresso-SCM-20261208"), str(probe)]

import osservatore_operativo as module
from conferma import wire
from permessi_sonda import release_request
from verifica import OPERATION

reservation, nonce = str(uuid4()), uuid4().hex
admitted = dict(operation=OPERATION,reservation=reservation,session=2)
claim = dict(action="ACQUIRE",claimSha256="a"*64,sessionNonce=uuid4().hex)
start = dict(action="START_ORIENTATION_PROBE",scriptSha256="b"*64)
close = dict(action="CLOSE_ORIENTATION_PROBE")
exit_proof = dict(reservation=reservation,observationSha256="c"*64,claimSha256=claim["claimSha256"])
requests = (start, close, release_request(exit_proof))
public = b"test public data"

def scenario(bad):
    events = []
    @contextmanager
    def prepare(**options):
        expected = module.service_endpoints(nonce)[1]
        assert options["scope"]["request"]=="orientation-"+nonce and options["live_pin"]["endpoint"]!=expected
        yield lambda: start
    @contextmanager
    def pipe_acl(**options):
        assert options["service_is_server"] is False
        yield None
    class Pipe:
        def __init__(self,address,_):
            assert address==module.service_endpoints(nonce)[1]
        def __enter__(self):
            return self
        def __exit__(self,*_):
            pass
        def begin_accept(self):
            events.append("acceptPosted")
    @contextmanager
    def scm(name,**controls):
        assert controls["address"] is None and events==["acceptPosted","observerReady"]
        assert controls["live"]() is True
        events.append("serviceBound")
        yield object(), controls["live"]
    @contextmanager
    def evidence(**options):
        assert options["script_sha256"]==start["scriptSha256"] and options["verify_image"] is module.verify_native_image
        events.append("evidenceOpened")
        yield SimpleNamespace(read_close=lambda:close,read_release=lambda:exit_proof)
    def sign(raw):
        body=json.loads(raw)
        assert body["admission"]==admitted and body["claim"]==claim
        events.append("signed")
        return b"x"*64
    def serve(_pipe,*,issuer,check,observe,seconds):
        assert check() and seconds==15
        for offset,request in enumerate(requests):
            actual=dict(request,scriptSha256="0"*64) if bad and offset==0 else request
            now=int(time.time()*1000)
            response=observe(wire(dict(schema="ZTF_ORIENTATION_ACTION_PERMIT_V1",request=actual,
                claimSha256=claim["claimSha256"],sessionNonce=claim["sessionNonce"],
                notBeforeMs=now-20,expiresAtMs=now+2000)))
            assert json.loads(response)["body"]["claim"]==claim

    def ready(address, observer_public, observer_sha256):
        assert address==module.service_endpoints(nonce)[1] and observer_public==public
        assert observer_sha256==sha256(public).hexdigest()
        events.append("observerReady")
        return True

    module.observe_preparation, module.endpoint_attributes, module.LocalPipe = prepare, pipe_acl, Pipe
    module.hold_service_peer, module.OrientationEvidence, module.serve_observer = scm, evidence, serve
    try:
        module.observe_attempt(authority=SimpleNamespace(read=lambda:admitted),admitted=admitted,claim=claim,
            work=Path("O:/")/reservation,nonce=nonce,live_token="d"*64,configuration=dict(subjectSha256="e"*64),
            profile_directory="C:/witness",parameters=dict(profile_slot=221,seconds=15,max_arcsec=.05,
            title="Witness",window_class=None),observer_public=public,observer_sha256=sha256(public).hexdigest(),
            sign=sign,image_sha256="f"*64,logon_sid="S-1-5-5-0-123",service_sid="S-1-5-80-1-2-3-4-5",
            verify_custody=lambda:True,ready=ready)
    except ValueError as exc:
        assert bad and str(exc)=="ZTF_PROBE_OBSERVER_EVIDENCE" and "signed" not in events, (str(exc),events)
        return "ZTF_PROBE_OBSERVER_EVIDENCE"
    assert not bad and events==["acceptPosted","observerReady","serviceBound","signed",
                                 "evidenceOpened","signed","signed"], events
    return True


print(json.dumps(dict(positive=scenario(False),wrongStart=scenario(True),evidenceStandIns=True,
                      serviceStarted=False,productionAdmission=False,pixInsightStarted=False),indent=2))
