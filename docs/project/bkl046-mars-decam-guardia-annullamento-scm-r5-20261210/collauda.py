"""Verify cancellation boundaries using real journals and simulated SCM calls."""
from base64 import b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from time import time_ns


ROOT=Path(__file__).resolve().parent
CONTROLLER=runpy.run_path(str(ROOT/"controllore.py"))
CHANNEL,DEPLOY,DELIVERY,OPERATOR=(CONTROLLER["load"](CONTROLLER[name])
                                 for name in ("CHANNEL","DEPLOY","DELIVERY","OPERATE"))
digest=lambda raw:sha256(raw).hexdigest()


def refuse(call,label):
    try:
        call()
    except ValueError as error:
        assert str(error)==label,str(error)
    else:
        raise AssertionError(label)


def configuration_tests():
    policy="a"*64
    subject="b"*64
    nonce="1"*32
    parent=CHANNEL["identity"](os.getpid())
    config={"policySha256":policy,"subjectSha256":subject,"nonce":nonce,"launcher":parent}
    encode=CHANNEL["encode"]
    b64=lambda raw:b64encode(raw).decode("ascii")
    handoff=encode({"scope":{"session":parent["session"],"operation":CONTROLLER["OP"],"nonce":"2"*32},
                    "callerPid":parent["pid"],"callerFiletime":parent["creationFiletime"],
                    "fd3":{"ack":{"callerPid":parent["pid"]}}})
    raw=encode({"schema":"BKL046_DECAM_DEPLOYMENT_REQUEST_R5_V1","handoff":b64(handoff),
                "handoffSha256":digest(handoff),"chain":{"subjectSha256":subject,
                "enrollmentRaw":b64(encode({"body":{"sessionNonce":nonce}}))}})
    request=encode({"action":"ISSUE_DEPLOYMENT","request":b64(raw),"policySha256":policy})
    job=b'{"fixture":true}'
    start=encode({"action":"START_OPERATOR","jobSha256":digest(job),"handoffSha256":digest(handoff)})
    mode="good"
    guard_closed=False
    entered=[]
    expires=time_ns()//1_000_000+60_000

    def guard():
        if guard_closed:
            raise ValueError("PIPE_CLOSED")

    def deploy(sent,pin,*,verify_caller):
        nonlocal guard_closed
        assert (sent,pin)==(raw,policy)
        guard_closed=mode=="cancel-deploy"
        verify_caller()
        entered.append("deploy")
        response=encode({"job":b64(job),"handoffSha256":digest(handoff),"jobFileSha256":digest(job)})
        return {"requestSha256":digest(raw),"responseSha256":digest(response),"policySha256":policy,
                "serviceStopped":True,"exitCode":0},response

    def operate(sent_job,sent_handoff,*,verify_caller):
        nonlocal guard_closed
        assert (sent_job,sent_handoff)==(job,handoff)
        guard_closed=mode=="cancel-operator"
        verify_caller()
        entered.append("operator")
        return {"jobSha256":digest(job),"handoffSha256":digest(handoff),"serviceStarted":True,"pid":1234}

    def bind():
        return CONTROLLER["bind_actions"](config,verify_peers=lambda:None,
            verify_approval=lambda *_:{"expiresAtMs":expires},deploy=deploy,operate=operate,channel=CHANNEL)

    mode="cancel-deploy"
    refuse(lambda:bind()(request,guard),"PIPE_CLOSED")
    assert not entered
    mode,guard_closed="cancel-operator",False
    handle=bind()
    handle(request,guard)
    refuse(lambda:handle(start,guard),"PIPE_CLOSED")
    assert entered==["deploy"]
    mode,guard_closed="good",False
    handle=bind()
    handle(request,guard)
    assert json.loads(handle(start,guard))["receipt"]["pid"]==1234
    assert entered==["deploy","deploy","operator"]


def journal_tests(root):
    initial="initial"
    old=digest(initial.encode())
    DEPLOY["run_once"].__globals__["COMMISSIONING"]=old
    for role,invoke in (("deployment",DEPLOY["run_once"]),("operator",OPERATOR["activate"])):
        for cancel_when in ("after-prepare","after-start"):
            folder=root/f"{role}-{cancel_when}"
            image=initial
            starts=0
            checks=0
            before={"state":1,"pid":0,"serviceError":0,"winError":0,"configuredType":16,
                    "runtimeType":16,"startMode":3,"sidType":3}
            before.update(name=DEPLOY["SERVICE"],account="NT SERVICE\\"+DEPLOY["SERVICE"])

            def observe():
                return {**before,"imagePathSha256":digest(image.encode())}

            def change(value):
                nonlocal image
                image=value

            def start():
                nonlocal starts
                starts+=1

            def verify():
                nonlocal checks
                checks+=1
                if (cancel_when=="after-prepare" and checks==4) or (cancel_when=="after-start" and starts):
                    raise ValueError("PIPE_CLOSED")

            context={"command":"fixture","commissioningPin":old,"requestSha256":"a"*64,
                     "jobSha256":"a"*64,"handoffSha256":"b"*64,"dispatcherSha256":"c"*64}
            specific=({"response":lambda:b"fixture","save":OPERATOR["durable"]} if role=="deployment"
                      else {"verify_running":lambda *_:None})
            refuse(lambda:invoke(folder,context,observe=observe,read_image=lambda:image,
                   set_image=change,start=start,verify=verify,**specific),"PIPE_CLOSED")
            retained=json.loads((folder/"90-retained.json").read_bytes())
            expected=cancel_when=="after-start"
            assert starts==int(expected) and retained["startCallEntered"] is expected
            assert retained["commissioningRestored"] is not expected and retained["inspectBeforeRetry"]
            assert retained["releaseInferred"] is False and retained["handoffSha256"]==context["handoffSha256"]
            assert image==("fixture" if expected else initial)
            assert not (folder/"04-running.json").exists() and not (folder/"04-stopped.json").exists()


def delivery_tests(root):
    for stop_at in (3,4):
        area=root/f"delivery-{stop_at}"
        area.mkdir()
        checks=0

        def verify_caller():
            nonlocal checks
            checks+=1
            if checks==stop_at:
                raise ValueError("PIPE_CLOSED")

        def read_record(path,limit):
            raw=path.read_bytes()
            assert len(raw)<=limit
            return (raw,path.stat().st_ino)

        refuse(lambda:DELIVERY["publish"](area,b"handoff",b"job",fence=verify_caller,
               verify=lambda _:True,check_record=read_record),"PIPE_CLOSED")
        if stop_at==3:
            assert not list(area.iterdir())
        else:
            assert [item.name for item in area.iterdir()]==["requests"]
            assert (area/"requests/handoff.json").read_bytes()==b"handoff"
            assert (area/"requests/job.json").read_bytes()==b"job"
            refuse(lambda:DELIVERY["publish"](area,b"other",b"other",fence=lambda:None,
                   verify=lambda _:True,check_record=read_record),"DECAM_SCM_DELIVERY_EXISTS")


if __name__=="__main__":
    configuration_tests()
    with TemporaryDirectory(prefix="decam-scm-cancel-") as work:
        journal_tests(Path(work))
        delivery_tests(Path(work))
    print(json.dumps({"actualControllerCallbacksVerified":True,"cancelledBothCallsBeforeEntry":True,
                      "cancellationAfterJournalBeforeScmRestoresImagePath":True,
                      "cancellationAfterEntryRetainsJournalAndConfiguration":True,
                      "journalBindsExactHandoffWithoutInferredRelease":True,
                      "cancelBeforeRenameLeavesNoRequest":True,"cancelAfterRenameRetainsExactPair":True,
                      "ordinarySuccessSequencePreserved":True,"actualNtfsJournal":True,
                      "scmCallsSimulated":True,"canonicalAdmissionRequested":False,"pixInsightStarted":False},indent=2))
