"""Exercise the administrator's exact binding without changing SCM."""
from base64 import b64encode
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys


HERE=Path(__file__).resolve().parent
API=runpy.run_path(str(HERE/"controllore.py"))
CHANNEL=API["load"](API["CHANNEL"])
sha=API["digest"]
encode=CHANNEL["encode"]
NONCE="1"*32
WINDOW="2"*32
SUBJECT="a"*64
POLICY="b"*64
JOB=b'{"test":"mandate"}'


def b64(raw):
    return b64encode(raw).decode("ascii")


def refuse(action,label):
    try:
        action()
    except ValueError as error:
        assert str(error)==label,str(error)
    else:
        raise AssertionError(label)


def exercise(raw):
    config=API["configuration"](raw)
    parent=config["launcher"]
    calls={"peers":0,"sign":0,"operate":0}
    approval={"expiresAtMs":123456789}
    invalid=False
    handoff=encode({"scope":{"session":parent["session"],"operation":API["OP"],"nonce":WINDOW},
                    "fd3":{"ack":{"callerPid":parent["pid"]}},"callerPid":parent["pid"],
                    "callerFiletime":parent["creationFiletime"]})

    def envelope(*,nonce=NONCE,change=None):
        body=handoff if change is None else encode(change(json.loads(handoff)))
        material=encode({"schema":"BKL046_DECAM_DEPLOYMENT_REQUEST_R5_V1","handoff":b64(body),
            "handoffSha256":sha(body),"chain":{"subjectSha256":SUBJECT,
            "enrollmentRaw":b64(encode({"body":{"sessionNonce":nonce}}))}})
        return encode({"action":"ISSUE_DEPLOYMENT","request":b64(material),"policySha256":POLICY})

    def verify():
        assert CHANNEL["identity"](os.getpid())==config["launcher"]
        calls["peers"]+=1

    def sign(raw,policy):
        assert API["scoped_request"](raw,config)==sha(handoff) and policy==POLICY
        calls["sign"]+=1
        response=encode({"job":b64(JOB),"handoffSha256":sha(handoff),"jobFileSha256":sha(JOB)})
        return {"requestSha256":sha(raw),"responseSha256":sha(response),"policySha256":policy,
                "serviceStopped":True,"exitCode":0},response

    def start(job,original,proof):
        assert (job,original)==(JOB,handoff)
        assert proof==approval
        calls["operate"]+=1
        return dict(jobSha256=sha(job),handoffSha256=sha(original),serviceStarted=True,pid=1234)

    def bind():
        return API["bind_actions"](config,verify_peers=verify,verify_approval=approve,
                                   deploy=sign,operate=start,channel=CHANNEL)

    def approve(bound,chain):
        assert bound==config and chain["subjectSha256"]==SUBJECT
        if invalid:
            raise ValueError("COMPOSITION_INVALID")
        return dict(approval)

    refuse(lambda:bind()(envelope(nonce="f"*32)),"DECAM_ADMIN_CONTROL_LAUNCHER_SCOPE")
    refuse(lambda:bind()(envelope(change=lambda row:{**row,"callerFiletime":"1"})),
           "DECAM_ADMIN_CONTROL_LAUNCHER_SCOPE")
    refuse(lambda:bind()(envelope(change=lambda row:{**row,"fd3":{"ack":{"callerPid":parent["pid"]+1}}})),
           "DECAM_ADMIN_CONTROL_LAUNCHER_SCOPE")
    assert calls["sign"]==calls["operate"]==0
    invalid=True
    refuse(lambda:bind()(envelope()),"COMPOSITION_INVALID")
    assert calls["sign"]==calls["operate"]==0
    invalid=False

    action=bind()
    assert json.loads(action(envelope()))["action"]=="ISSUE_DEPLOYMENT_RESULT"
    start_request=encode({"action":"START_OPERATOR","jobSha256":sha(JOB),"handoffSha256":sha(handoff)})
    response=json.loads(action(start_request))
    assert response["receipt"]["pid"]==1234 and calls["sign"]==calls["operate"]==1
    refuse(lambda:action(envelope()),"DECAM_ADMIN_CHANNEL_ORDER")
    action=bind()
    action(envelope())
    invalid=True
    refuse(lambda:action(start_request),"COMPOSITION_INVALID")
    assert calls["sign"]==2 and calls["operate"]==1


if __name__=="__main__":
    for key in ("CHANNEL","ACCESS","DEPLOY","DELIVERY","OPERATE"):
        API["load"](API[key])
    sid=sys.argv[1]
    fixture=CHANNEL["identity"](os.getpid())
    raw=encode(dict(nonce=NONCE,subjectSha256=SUBJECT,policySha256=POLICY,
                    launcher=fixture,bridge=fixture,userSid=sid,
                    composition={key:b64(b"{}") for key in API["FIELDS"]}))
    exercise(raw)
    config=API["configuration"](raw)
    refuse(lambda:API["verify_composition"](config,{"subjectSha256":SUBJECT,"trustSha256":"a"*64}),
           "DECAM_COMPOSITION_TRUST")
    blocked=subprocess.run([sys.executable,"-I","-S","-B",str(HERE/"controllore.py")],
                           input=raw,capture_output=True,timeout=5)
    assert blocked.returncode==13 and blocked.stderr.strip()==b"DECAM_ADMIN_CONTROL_ADMIN_CONTEXT"
    print(json.dumps({"actualControllerDependenciesVerified":True,"liveLauncherIdentityVerified":True,
                      "differentEnrollmentRefusedBeforeInvocation":True,"wrongLauncherFiletimeRefusedBeforeInvocation":True,
                      "wrongFd3CallerRefusedBeforeInvocation":True,"distinctValidEnrollmentAndWindowNonces":True,
                      "deploymentThenExactOperatorJobVerified":True,"ordinaryTokenRefused":True,
                      "compositionFailureRefusedBeforeBothScmCalls":True,
                      "pinnedNodeVerifierRefusedFixtureTrust":True,
                      "serviceInvocationsSimulated":True,"actualScmStarted":False,"canonicalAdmissionRequested":False,
                      "pixInsightStarted":False},indent=2))
