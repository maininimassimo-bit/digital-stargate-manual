from base64 import b64decode,b64encode
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).parent.parent/"BKL046-MARS-PJSR-workload-v372"))
from broker_pipe import serve,transact_server,transact_client

def get():
    raw=sys.stdin.buffer.readline(10001)
    if not raw or len(raw)>10000:raise ValueError("FIXTURE_PIPE_CONTROL")
    return json.loads(raw)
def emit(**row):
    print(json.dumps(row),flush=True)

role,name,sid=sys.argv[1:]
if role=="server":
    with serve(name,service_sid=sid,operator_sid=sid,fixture=True) as handle:
        emit(status="READY")
        ctl=get()
        def respond(body,pid):
            emit(status="REQUEST",raw=b64encode(body).decode(),clientPid=pid)
            return b64decode(get()["raw"],validate=True)
        try:
            actual=transact_server(handle,expected_client=lambda pid:pid>0,respond=respond)
        except (OSError,ValueError,KeyError) as exc:
            emit(status="RETAINED",reason=str(exc))
            raise SystemExit(13) from None
        emit(status="ACKNOWLEDGED",clientPid=actual)
elif role=="client":
    ctl=get()
    def verify(raw):
        emit(status="REPLY",raw=b64encode(raw).decode())
        if get()!={"accepted":True}: raise ValueError("FIXTURE_SIGNATURE_REJECTED")
        return True
    try:
        assert transact_client(name,b64decode(ctl["raw"],validate=True),expected_server=ctl["serverPid"],
                               verify_reply=verify,fixture=True)
    except (OSError,ValueError,KeyError) as exc:
        emit(status="RETAINED",reason=str(exc))
        raise SystemExit(13) from None
    emit(status="VERIFIED")
else:
    raise ValueError("FIXTURE_PIPE_ROLE")
