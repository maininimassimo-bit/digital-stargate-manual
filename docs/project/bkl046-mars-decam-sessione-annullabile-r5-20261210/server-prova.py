"""Simulate SCM receipts over the real launcher bridge."""
from base64 import b64encode
import json
import os
from pathlib import Path
import runpy
import sys
from time import sleep


HERE=Path(__file__).resolve().parent
API=runpy.run_path(str(HERE/"ponte.py"))["load"]()
POLICY="b"*64
SUBJECT="a"*64
HANDOFF=b'{"nonce":"fixture","creationFiletime":1795441506472771900}'
JOB=API["encode"]({"fixture":"mandate","material":"p"*95000})
sha=API["sha"]


def deploy(raw,policy):
    assert policy==POLICY and len(raw)>100000
    response=API["encode"]({"job":b64encode(JOB).decode(),"handoffSha256":sha(HANDOFF),"jobFileSha256":sha(JOB)})
    pin="c"*64
    return dict(service="DSGDecamV4Deployment",requestSha256=sha(raw),responseSha256=sha(response),policySha256=POLICY,
                imagePathSha256=pin,serviceStopped=True,exitCode=0),response


def operate(job,handoff):
    assert job==JOB and handoff==HANDOFF
    return dict(jobSha256=sha(job),handoffSha256=sha(handoff),serviceStarted=True,pid=1234)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="identity":
        print(json.dumps(API["identity"](int(sys.argv[2]))))
    elif len(sys.argv)==5 and sys.argv[1]=="server":
        nonce,sid,mode=sys.argv[2:]
        expected=json.loads(sys.stdin.readline())
        own=API["identity"](os.getpid())
        dispatch=API["role_dispatch"](SUBJECT,POLICY,deploy,operate)

        def guarded(raw,guard):
            if mode=="abort":
                print("REQUEST",flush=True)
                sleep(.55)
            guard()
            assert mode=="normal","Dispatch entered after client cancellation"
            return dispatch(raw)

        try:
            API["serve"](nonce=nonce,user_sid=sid,client=expected,server=own,
                         handle_action=guarded, ready=lambda:print("READY",flush=True),fixture=True)
        except (OSError,ValueError) as error:
            if mode!="abort" or not(getattr(error,"winerror",None) in (6,109,232,233,87)
                                     or str(error)=="PJSR_BROKER_PIPE_PEER_PID"):
                raise
            print("CLOSED",flush=True)
    else:
        raise SystemExit(13)
