from hashlib import sha256
import json
from pathlib import Path
import sys

home=Path(__file__).parent.parent/"BKL046-MARS-roundtrip-operatore-node-v1"
raw=(home/"canale.py").read_bytes()
assert sha256(raw).hexdigest()=="c7fa55db4aa29e671c26b981ecaebe38cea8371361a068e297ad2dc9da91af60"
wire={}
exec(compile(raw,str(home/"canale.py"),"exec"),wire)
packet=json.loads(sys.stdin.buffer.readline())
channel=wire["ParentAuthority"](
    sys.stdin.buffer,sys.stdout.buffer,operator_pid=packet["operator"],
    reservation=packet["reservation"],operator_guard=lambda:True)
try:
    if packet["mode"]=="outOfOrder":
        channel.exchange("CLOSE_NATURAL",packet["close"],timeout=2)
        raise AssertionError("out of order accepted")
    start=channel.exchange("START_NATIVE",packet["start"],timeout=3)
    assert start["request"]==packet["start"]
    close=channel.exchange("CLOSE_NATURAL",packet["close"],timeout=3)
    assert close["request"]==packet["close"]
    assert channel.exchange("OUTCOME",packet["outcome"],timeout=3) is True
except ValueError as exc:
    print(str(exc),file=sys.stderr)
    raise SystemExit(13) from None
