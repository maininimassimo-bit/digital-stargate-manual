from base64 import b64decode,b64encode
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

home=Path(__file__).parent.parent/"BKL046-MARS-PJSR-workload-v372"
source=home/"broker_pipe.py"
raw=source.read_bytes()
if sha256(raw).hexdigest()!="a2474e4ced630946526a1c76e7edcd53aefc70c61999337606ffd721c4ace18a":
    raise ValueError("PJSR_BROKER_WIRE_PIN")
transport={"__file__":str(source)}
exec(compile(raw,str(source),"exec"),transport)

def receive():
    line=sys.stdin.buffer.readline(10001)
    if not line.endswith(b"\n") or len(line)>10000:
        raise ValueError("PJSR_BROKER_CONTROL_PACKET")
    return json.loads(line)

def emit(**row):
    print(json.dumps(row),flush=True)

def main():
    init=receive()
    if set(init)!={"endpoint","fixture","packet","serverPid"}:
        raise ValueError("PJSR_BROKER_CONTROL_FIELDS")
    request_raw=b64decode(init["packet"],validate=True)
    request=json.loads(request_raw)
    if set(request)!={"challenge","operatorPid","permit","request"} or request["operatorPid"]!=os.getppid():
        raise ValueError("PJSR_BROKER_CONTROL_ORIGIN")
    request["operatorPid"]=os.getpid()
    normalized=json.dumps(request,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")
    def verify(reply):
        emit(status="REPLY",raw=b64encode(reply).decode("ascii"))
        return receive()=={"verifiedSha256":sha256(reply).hexdigest()}
    outcome=transport["transact_client"](init["endpoint"],normalized,expected_server=init["serverPid"],
                                           verify_reply=verify,fixture=init["fixture"])
    if outcome is not True:
        raise ValueError("PJSR_BROKER_CONTROL_UNCONFIRMED")
    emit(status="ACK_SENT")

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,TypeError,KeyError) as error:
        print(str(error),file=sys.stderr)
        raise SystemExit(13) from None
