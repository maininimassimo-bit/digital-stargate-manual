"""Test the dispatch exchange using real local named pipes and disposable processes."""
from base64 import b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
from time import monotonic,sleep
import runpy
import subprocess
import sys
from uuid import uuid4


HERE=Path(__file__).resolve().parent
API=runpy.run_path(str(HERE/"canale.py"))
encode=API["encode"]
sha=API["sha"]
SUBJECT="a"*64
POLICY="b"*64
HANDOFF=b'{"creationFiletime":1795441506472771900,"request":"fixture"}'
JOB=encode({"fixture":"signed-mandate","material":"p"*96000})
TEST_BUDGET=(9,4,2.4,1.8)


def b64(raw):
    return b64encode(raw).decode("ascii")


def first(subject=SUBJECT):
    raw=encode({"schema":"BKL046_DECAM_DEPLOYMENT_REQUEST_R5_V1",
                "chain":{"subjectSha256":subject,"fixtureMaterial":"a"*100000},
                "handoffSha256":sha(HANDOFF),"handoff":b64(HANDOFF)})
    return encode({"action":"ISSUE_DEPLOYMENT","request":b64(raw),"policySha256":POLICY})


def last(pin=sha(JOB)):
    return encode({"action":"START_OPERATOR","jobSha256":pin,"handoffSha256":sha(HANDOFF)})


def deploy(raw,policy):
    assert policy==POLICY and len(raw)>100000
    response=encode({"job":b64(JOB),"handoffSha256":sha(HANDOFF),"jobFileSha256":sha(JOB)})
    return dict(requestSha256=sha(raw),responseSha256=sha(response),policySha256=policy,serviceStopped=True,exitCode=0),response


def operate(job,handoff):
    assert job==JOB and handoff==HANDOFF
    return dict(jobSha256=sha(job),handoffSha256=sha(handoff),serviceStarted=True,pid=1234)


def server(nonce,sid,mode):
    client=json.loads(sys.stdin.readline())
    own=API["identity"](os.getpid())
    dispatch=API["role_dispatch"](SUBJECT,POLICY,deploy,operate)

    def handle(raw,guard):
        if json.loads(raw)["action"]=="ISSUE_DEPLOYMENT":
            sleep(1.65 if mode=="normal" else .4)
        guard()
        assert mode=="normal","An operation passed the closed-client guard"
        return dispatch(raw)

    try:
        API["serve"](nonce=nonce,user_sid=sid,client=client,server=own,
                     handle_action=handle,ready=lambda:print("READY",flush=True),
                     fixture=True,limits=TEST_BUDGET)
    except (OSError,ValueError) as error:
        if mode!="disconnect" or not(getattr(error,"winerror",None) in (109,232,233) or
                                     str(error)=="PJSR_BROKER_PIPE_PEER_PID"):
            raise
        print("DISCONNECTED",flush=True)


def refuse(run,label):
    try:
        run()
    except ValueError as error:
        assert str(error)==label,str(error)
    else:
        raise AssertionError(label)


def actual_pipe(sid,mode):
    nonce=uuid4().hex
    with subprocess.Popen([sys.executable,"-I","-S","-B",__file__,"server",nonce,sid,mode],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as broker:
        try:
            own=API["identity"](os.getpid())
            other=API["identity"](broker.pid)
            broker.stdin.write(encode(own)+b"\n")
            broker.stdin.close()
            line=broker.stdout.readline()
            assert line==b"READY\r\n" or line==b"READY\n",(line,broker.stderr.read())

            if mode=="disconnect":
                pipe=API["io"]()
                name=API["PREFIX"]+"-fixture-"+nonce
                handle=pipe["kernel"].CreateFileW(name,0x100083,0,None,3,0x40110000,None)
                assert handle!=pipe["INVALID_HANDLE"]
                try:
                    pipe["assert_peer"](handle,False,broker.pid)
                    pipe["write"](handle,first(),monotonic()+2)
                    sleep(.15)
                finally:
                    pipe["win"].CloseHandle(handle)
                assert broker.wait(timeout=5)==0,broker.stderr.read()
                assert broker.stdout.read().strip()==b"DISCONNECTED"
                return

            def check_deploy(raw):
                row=json.loads(raw)
                assert row["action"]=="ISSUE_DEPLOYMENT_RESULT"
                assert row["receipt"]["serviceStopped"]
                sleep(.4)
                return row["receipt"]["responseSha256"]

            def check_operator(raw):
                row=json.loads(raw)
                assert row["action"]=="START_OPERATOR_RESULT"
                assert row["receipt"]["pid"]==1234
                return row["receipt"]["handoffSha256"]

            bad={**other,"creationFiletime":"1"}
            refuse(lambda:API["exchange"](nonce=nonce,client=own,server=bad,steps=[],fixture=True),
                   "DECAM_ADMIN_CHANNEL_PEER")
            def after_idle():
                sleep(1.85)
                return first()

            elapsed=monotonic()
            assert API["exchange"](nonce=nonce,client=own,server=other,
                steps=[(after_idle,check_deploy),(last,check_operator)],fixture=True,limits=TEST_BUDGET)==[sha(deploy(
                    API["decode"](json.loads(first())["request"],126976),POLICY)[1]),sha(HANDOFF)]
            assert monotonic()-elapsed>TEST_BUDGET[2]
            assert broker.wait(timeout=5)==0,broker.stderr.read()
        finally:
            if broker.poll() is None:
                broker.kill()
                broker.wait(timeout=5)


if __name__=="__main__":
    if len(sys.argv)==5 and sys.argv[1]=="server":
        server(*sys.argv[2:])
        raise SystemExit(0)

    bad=API["role_dispatch"](SUBJECT,POLICY,deploy,operate)
    refuse(lambda:bad(first("f"*64)),"DECAM_ADMIN_CHANNEL_SUBJECT")
    refuse(lambda:bad(last()),"DECAM_ADMIN_CHANNEL_FRAME")
    replay=API["role_dispatch"](SUBJECT,POLICY,deploy,operate)
    replay(first())
    refuse(lambda:replay(last("f"*64)),"DECAM_ADMIN_CHANNEL_OPERATOR_SCOPE")
    refuse(lambda:replay(last()),"DECAM_ADMIN_CHANNEL_ORDER")
    refuse(lambda:API["Budget"](False,TEST_BUDGET),"DECAM_ADMIN_CHANNEL_BUDGET")
    actual_pipe(sys.argv[1],"normal")
    actual_pipe(sys.argv[1],"disconnect")
    print(json.dumps({"actualWin32NamedPipe":True,"requestAndResponseOver100k":True,"realProcessFiletimeChecked":True,
                      "subjectMismatchRefused":True,"wrongOrderRefused":True,"differentMandateRefused":True,
                      "retryAfterMismatchRefused":True,"bothActionsCorrelated":True,
                      "requestIdleResponseAndAcknowledgementSeparate":True,"closedClientRefusedAtGuard":True,
                      "overrideOnlyInFixture":True,"productionBudgetsSeconds":API["LIMITS"],
                      "actualScmStarted":False,"serviceRepliesSimulated":True,"canonicalAdmissionRequested":False,
                      "pixInsightStarted":False},indent=2))
