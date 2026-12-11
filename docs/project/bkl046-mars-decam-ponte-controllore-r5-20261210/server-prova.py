"""Simulate SCM receipts over the real launcher bridge."""
from base64 import b64encode
import json
import os
from pathlib import Path
import runpy
import sys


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
    elif len(sys.argv)==4 and sys.argv[1]=="server":
        nonce,sid=sys.argv[2:]
        expected=json.loads(sys.stdin.readline())
        own=API["identity"](os.getpid())
        API["serve"](nonce=nonce,user_sid=sid,client=expected,server=own,
                     handle_action=API["role_dispatch"](SUBJECT,POLICY,deploy,operate),
                     ready=lambda:print("READY",flush=True),fixture=True)
    else:
        raise SystemExit(13)