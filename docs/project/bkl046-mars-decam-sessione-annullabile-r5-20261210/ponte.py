"""Transfer the launcher's two bounded dispatch messages through one local Win32 pipe."""
from base64 import b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/"BKL046-MARS-DECam-Canale-Controllore-R5-Scadenze-20261210/canale.py"
PIN="a1b0c40598e90d70cc92fef634b317676df7ff3fddcb59a026d068f89b2903eb"
LIMIT=247808
ACTIONS=("ISSUE_DEPLOYMENT","START_OPERATOR")
OUTCOMES=("ISSUE_DEPLOYMENT_RESULT","START_OPERATOR_RESULT")


def need(ok,label):
    if not ok:
        raise ValueError(label)


def load():
    raw=SOURCE.read_bytes()
    need(sha256(raw).hexdigest()==PIN,"DECAM_ADMIN_BRIDGE_DEPENDENCY")
    result={"__name__":"pinned_admin_pipe","__file__":str(SOURCE)}
    exec(compile(raw,str(SOURCE),"exec"),result)
    return result


def fields(row,names):
    need(type(row) is dict and set(row)==set(names),"DECAM_ADMIN_BRIDGE_FRAME")
    return row


def take():
    raw=sys.stdin.buffer.readline(LIMIT+1)
    need(0<len(raw)<=LIMIT and raw.endswith(b"\n"),"DECAM_ADMIN_BRIDGE_FRAME")
    return json.loads(raw)


def send(row):
    raw=json.dumps(row,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")+b"\n"
    need(len(raw)<=LIMIT,"DECAM_ADMIN_BRIDGE_OUTPUT")
    sys.stdout.buffer.write(raw)
    sys.stdout.buffer.flush()


def main():
    api=load()
    first=fields(take(),("parent","nonce","fixture"))
    parent=first["parent"]
    need(type(first["fixture"]) is bool and type(first["nonce"]) is str and api["NONCE"].fullmatch(first["nonce"])
         and parent["pid"]==os.getppid() and parent["session"]>0,
         "DECAM_ADMIN_BRIDGE_PARENT")
    need(api["identity"](os.getppid())==parent,"DECAM_ADMIN_BRIDGE_PARENT")
    child=api["identity"](os.getpid())
    need(child["session"]==parent["session"],"DECAM_ADMIN_BRIDGE_SESSION")
    send({"ready":child})
    bound=fields(take(),("server",))
    api["check_context"](first["nonce"],child,bound["server"])
    send({"bound":True})

    def step(action,outcome):
        def make():
            need(api["identity"](os.getppid())==parent,"DECAM_ADMIN_BRIDGE_PARENT")
            payload=fields(take(),("request",))["request"]
            need(type(payload) is dict and payload.get("action")==action,"DECAM_ADMIN_BRIDGE_ORDER")
            return api["encode"](payload)

        def check(response):
            need(api["identity"](os.getppid())==parent and json.loads(response).get("action")==outcome,
                 "DECAM_ADMIN_BRIDGE_RESPONSE")
            send({"packet":b64encode(response).decode("ascii")})
            need(fields(take(),("verified",))["verified"] is True,"DECAM_ADMIN_BRIDGE_UNACKNOWLEDGED")
            return True

        return make,check

    completed=api["exchange"](nonce=first["nonce"],client=child,server=bound["server"],
                             steps=[step(a,b) for a,b in zip(ACTIONS,OUTCOMES,strict=True)],fixture=first["fixture"])
    need(completed==[True,True],"DECAM_ADMIN_BRIDGE_INCOMPLETE")
    send({"completed":True})


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,TypeError,KeyError,TimeoutError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_ADMIN_BRIDGE_FAILED",file=sys.stderr)
        raise SystemExit(13)
