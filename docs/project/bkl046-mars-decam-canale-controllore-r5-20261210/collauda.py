"""Test the dispatch exchange using real local named pipes and disposable processes."""
from base64 import b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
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


def server(nonce,sid):
    client=json.loads(sys.stdin.readline())
    own=API["identity"](os.getpid())
    API["serve"](nonce=nonce,user_sid=sid,client=client,server=own,
                 handle_action=API["role_dispatch"](SUBJECT,POLICY,deploy,operate),
                 ready=lambda:print("READY",flush=True),fixture=True)


def refuse(run,label):
    try:
        run()
    except ValueError as error:
        assert str(error)==label,str(error)
    else:
        raise AssertionError(label)


def actual_pipe(sid):
    nonce=uuid4().hex
    with subprocess.Popen([sys.executable,"-I","-S","-B",__file__,"server",nonce,sid],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as broker:
        try:
            own=API["identity"](os.getpid())
            other=API["identity"](broker.pid)
            broker.stdin.write(encode(own)+b"\n")
            broker.stdin.close()
            line=broker.stdout.readline()
            assert line==b"READY\r\n" or line==b"READY\n",(line,broker.stderr.read())

            def check_deploy(raw):
                row=json.loads(raw)
                assert row["action"]=="ISSUE_DEPLOYMENT_RESULT"
                assert row["receipt"]["serviceStopped"]
                return row["receipt"]["responseSha256"]

            def check_operator(raw):
                row=json.loads(raw)
                assert row["action"]=="START_OPERATOR_RESULT"
                assert row["receipt"]["pid"]==1234
                return row["receipt"]["handoffSha256"]

            bad={**other,"creationFiletime":"1"}
            refuse(lambda:API["exchange"](nonce=nonce,client=own,server=bad,steps=[],fixture=True),
                   "DECAM_ADMIN_CHANNEL_PEER")
            assert API["exchange"](nonce=nonce,client=own,server=other,
                steps=[(first,check_deploy),(last,check_operator)],fixture=True)==[sha(deploy(
                    API["decode"](json.loads(first())["request"],126976),POLICY)[1]),sha(HANDOFF)]
            assert broker.wait(timeout=5)==0,broker.stderr.read()
        finally:
            if broker.poll() is None:
                broker.kill()
                broker.wait(timeout=5)


if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="server":
        server(*sys.argv[2:])
        raise SystemExit(0)

    bad=API["role_dispatch"](SUBJECT,POLICY,deploy,operate)
    refuse(lambda:bad(first("f"*64)),"DECAM_ADMIN_CHANNEL_SUBJECT")
    refuse(lambda:bad(last()),"DECAM_ADMIN_CHANNEL_FRAME")
    replay=API["role_dispatch"](SUBJECT,POLICY,deploy,operate)
    replay(first())
    refuse(lambda:replay(last("f"*64)),"DECAM_ADMIN_CHANNEL_OPERATOR_SCOPE")
    refuse(lambda:replay(last()),"DECAM_ADMIN_CHANNEL_ORDER")
    actual_pipe(sys.argv[1])
    print(json.dumps({"actualWin32NamedPipe":True,"requestAndResponseOver100k":True,"realProcessFiletimeChecked":True,
                      "subjectMismatchRefused":True,"wrongOrderRefused":True,"differentMandateRefused":True,
                      "retryAfterMismatchRefused":True,"bothActionsCorrelated":True,
                      "actualScmStarted":False,"serviceRepliesSimulated":True,"canonicalAdmissionRequested":False,
                      "pixInsightStarted":False},indent=2))