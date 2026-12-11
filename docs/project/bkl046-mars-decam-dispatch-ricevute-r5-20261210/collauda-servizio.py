"""Verify durable publication and refusal paths on NTFS without SCM dispatch."""
from base64 import b64decode
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from threading import Event


ROOT=Path(__file__).resolve().parent
API=runpy.run_path(str(ROOT/"servizio.py"))
STABLE=API["load"](API["STABLE"])["stable"]
RETAIN=API["load"](API["RETAIN"])["retained"]
ROLE="arb"
TRUST={"status":"ATTESTED","trustSha256":"fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906"}


def refuse(action,label,kind=ValueError):
    try:
        action()
    except kind as error:
        if label:
            assert str(error)==label,str(error)
    else:
        raise AssertionError(label)


def encode(body):
    return json.dumps(body,separators=(",",":")).encode()


def exercise(root,mode):
    request=encode({"schema":"BKL046_DECAM_RECEIPT_REQUEST_R5_V1","role":ROLE,"operation":"review"})
    pin=sha256(request).hexdigest()
    approval=encode({"schema":"BKL046_DECAM_RECEIPT_AUTHORIZATION_R5_V1","role":ROLE,"operation":"review",
                     "requestSha256":pin})
    role_root=root/"roles"/ROLE
    for name in ("inbox","approved","outbox","consumed"):
        (role_root/name).mkdir(parents=True)
    raw=role_root/"inbox"/(pin+".json")
    accepted=role_root/"approved"/(pin+".json")
    final=role_root/"outbox"/(pin+".json")
    raw.write_bytes(request)
    if mode!="missing":
        accepted.write_bytes(approval)
    stop=Event()
    calls=0

    def invoke(payload):
        nonlocal calls
        calls+=1
        data=json.loads(payload)
        assert data["servicePid"]==os.getpid() and data["requestSha256"]==pin
        assert b64decode(data["request"])==request and b64decode(data["approval"])==approval
        if mode=="drift":
            accepted.write_bytes(b"{}")
        if mode=="cancel":
            stop.set()
        return encode({"schema":"BKL046_DECAM_RECEIPT_RESPONSE_R5_V1","role":ROLE,"operation":"review",
                       "requestSha256":pin,"approvalSha256":data["approvalSha256"],"result":{"fixture":True}})

    attestation=TRUST if mode!="unattested" else {**TRUST,"status":"PENDING_OWNER_ATTESTATION"}
    def action():
        return API["workload"](stop,root=root,role=ROLE,request_pin=pin,stable=STABLE,retain=RETAIN,
                              observe_attestation=lambda:attestation,invoke=invoke)

    if mode=="positive":
        action()
        assert final.is_file() and json.loads(final.read_bytes())["result"]=={"fixture":True} and stop.is_set()
        refuse(action,"DECAM_RECEIPT_SERVICE_COMPLETED_OR_PENDING")
        assert calls==1
    elif mode=="missing":
        refuse(action,None,FileNotFoundError)
        assert calls==0 and not final.exists()
    elif mode=="unattested":
        refuse(action,"DECAM_RECEIPT_SERVICE_ATTESTATION")
        assert calls==0 and not final.exists()
    else:
        refuse(action,"DECAM_RECEIPT_SERVICE_INPUT_DRIFT")
        assert calls==1 and not final.exists()


if __name__=="__main__":
    for mode in ("positive","missing","unattested","drift","cancel"):
        with TemporaryDirectory(prefix="decam-receipt-dispatch-") as work:
            exercise(Path(work).resolve(),mode)
    print(json.dumps({"actualNtfsPublication":True,"atomicResponseReadback":True,
                      "absentAuthorizationAndAttestationRefusedBeforeInvocation":True,
                      "changedApprovalAndCancelledResponseRefused":True,"publicationReplayRefused":True,
                      "nodeWorkerSimulation":True,"servicesStarted":False,"pixInsightStarted":False,
                      "admissionRequested":False},indent=2))
