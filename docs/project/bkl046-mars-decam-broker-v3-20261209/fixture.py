from base64 import b64decode,b64encode
import json
from os import getpid
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).parent))
from servi import LiveProcess,request_permits,serve_permits


def get():
    raw=sys.stdin.buffer.readline(10001)
    if not raw or len(raw)>10000:
        raise ValueError("FIXTURE_PIPE_CONTROL")
    return json.loads(raw)


def emit(**row):
    print(json.dumps(row),flush=True)


role,name,sid=sys.argv[1:]
with LiveProcess(getpid()) as me:
    facts=me.observe()
emit(status="IDENTITY",facts=facts)
parameters=get()
operator=parameters["operator"]
broker=parameters["broker"]
scope=parameters["scope"]


def sign(request,pid):
    emit(status="REQUEST",request=request,clientPid=pid)
    return b64decode(get()["signed"],validate=True)


def ready_server(action):
    emit(status="READY",action=action)


def ready_client(action,request):
    emit(status="AWAIT",action=action)
    command=get()
    if not command.get("ready"):
        raise ValueError("FIXTURE_SIGNER_NOT_READY")
    return command.get("override",request)


def verify(request,reply):
    emit(status="REPLY",request=request,raw=b64encode(reply).decode())
    return get()=={"accepted":True}


try:
    if role=="server":
        serve_permits(name,service_sid=sid,operator_sid=sid,operator=operator,broker=broker,
            scope=scope,expires_ms=parameters["expiresMs"],respond=sign,ready=ready_server,fixture=True)
    elif role=="client":
        request_permits(name,requests=parameters["requests"],operator=operator,broker=broker,
            scope=scope,verify=verify,ready=ready_client,fixture=True)
    else:
        raise ValueError("FIXTURE_ROLE")
except (OSError,ValueError) as exc:
    emit(status="RETAINED",reason=str(exc))
    raise SystemExit(13) from None
emit(status="DONE")
