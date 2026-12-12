from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from os import environ
import json
from pathlib import Path
from threading import Event
from time import monotonic,sleep
from uuid import uuid4

import integra as a
import test_sequenza as legacy
from trasporto import encode

root=Path(__file__).parent
before=(a.BASE/"BKL046-MARS-DECam-descrittore-Gaia-v3"/"descrittore-candidato-Gaia-v3.json").read_bytes()
assert sha256(before).hexdigest()==a.DESCRIPTOR_SHA256

def run(case,expected,requests):
    reservation=str(uuid4())
    request="fixture-"+uuid4().hex
    slots={"Orion":"orion-"+request,"M20":"m20-"+request}
    scope={"operation":a.OPERATION,"reservation":reservation,"session":2,"nonce":uuid4().hex}
    legacy.BASE=a.scope_for_sequence(scope,request)
    legacy.SLOTS=slots
    args,_=legacy.make("positiveModelMissing" if case=="badModel" else
                       ("noApprovedCause" if case=="nativeLexiconUnverified" else None))
    directory=root/reservation
    directory.mkdir()
    stopped=Event()
    authenticated=[]
    collected={}
    live=True
    def authenticate(slot,raw):
        nonlocal live
        if case=="lostAdmission":
            live=False
        authenticated.append(slot["field"])
        return case!="badAuthenticator"
    def artifact(slot,name,needed,pin):
        row=collected[slot["field"]][name]
        return b"tampered" if (case=="badArtifact" and name=="console") else row
    mailbox=a.bind_mailbox(directory,scope=scope,request=request,slots=slots,
                           descriptor_sha256=("0"*64 if case=="wrongDescriptor" else a.DESCRIPTOR_SHA256),
                           observer=lambda _sequence:live,authenticate=authenticate,read_artifact=artifact)
    if case=="collision":
        (directory/"stage-1-reply.json").write_bytes(b"{}")
    def producer():
        for sequence,field in enumerate(slots,1):
            request_file=directory/f"stage-{sequence}-request.json"
            end=monotonic()+3
            while not request_file.is_file():
                if stopped.is_set():
                    return
                assert monotonic()<end,"Fixture producer timed out"
                sleep(.01)
            wire=request_file.read_bytes()
            body=json.loads(wire)
            slot=body["scope"]
            row=args["acquire"](slot)
            pins={}
            data={}
            for name in ("calibration","calibratedImage","console","model"):
                raw=row.pop(name)
                if raw:
                    data[name]=raw
                    pins[name]={"byteLength":len(raw),"sha256":sha256(raw).hexdigest()}
            collected[field]=data
            for key in ("startUtc","endUtc"):
                row[key]=row[key].isoformat()
            response=encode(dict(schema="BKL046_DECAM_STAGE_REPLY_V1",scope=slot,
                           nonce=("0"*32 if case=="badNonce" else scope["nonce"]),
                           descriptorSha256=a.DESCRIPTOR_SHA256,sequence=sequence,
                           requestSha256=sha256(wire).hexdigest(),artifacts=pins,evidence=row))
            tmp=directory/f"fixture-stage-{sequence}.tmp"
            with tmp.open("xb") as f:
                f.write(response)
            tmp.rename(directory/f"stage-{sequence}-reply.json")
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(producer)
        try:
            actual=a.execute_mailbox(mailbox,scope=scope,request=request,slots=slots,
                            spectral=args["spectral"],assert_custody=lambda _:True,seconds=2)
        except ValueError as exc:
            actual=str(exc)
        finally:
            stopped.set()
            future.result(timeout=4)
    seen=[field for n,field in enumerate(slots,1) if (directory/f"stage-{n}-request.json").exists()]
    assert actual==expected and len(seen)==requests,(case,actual,seen)
    return dict(case=case,outcome=actual,requests=seen,authenticated=authenticated)

cases=[
    ("valid","NEGATIVE_COVERAGE_DIAGNOSTIC_PASS",2),
    ("nativeLexiconUnverified","NEGATIVE_CAUSE_UNPROVEN",2),
    ("badModel","NO_VALID_POSITIVE",1),
    ("wrongDescriptor","DECAM_INTEGRATION_DESCRIPTOR",0),
    ("badNonce","DECAM_MAILBOX_REPLY_BINDING",1),
    ("badAuthenticator","DECAM_MAILBOX_PRODUCER",1),
    ("badArtifact","DECAM_MAILBOX_ARTIFACT_BYTES",1),
    ("lostAdmission","DECAM_MAILBOX_ADMISSION",1),
    ("collision","DECAM_MAILBOX_COLLISION",0),
]
report={"schema":"BKL046_MARS_DECAM_SEQUENCE_MAILBOX_FIXTURE_V1","descriptorSha256":a.DESCRIPTOR_SHA256,
        "cases":[run(*c) for c in cases],"win32TransportUsed":True,"producerSimulated":True,
        "canonicalAdmissionRequested":False,"pixInsightStarted":False,"scientificClosures":0}
raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
with (root/environ.get("BKL046_TEST_REPORT","riscontro.json")).open("xb") as f:
    f.write(raw)
print(sha256(raw).hexdigest(),len(cases))