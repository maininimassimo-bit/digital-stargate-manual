"""Exercise the actual parent publisher against the JS writer's captured frames."""
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import mkdtemp
from time import monotonic

root=Path(__file__).parent
sys.path.insert(0,str(root))
for path,pin in (
    ("O:/BKL046-MARS-DECam-consenso-pipe-20261203/duplex.py","f40d86a5807d55c04c9ad7c6d295e6427d81202a6eb964f14c6c1473088c4e63"),
    ("O:/BKL046-MARS-DECam-SPFC-pipe-20261203/spfc_pipe.py","c48af3049b5a66e6bd86d46c5b0b44da418e2d58f8812f5eee2f6c48d11258df"),
):
    raw=Path(path).read_bytes()
    assert sha256(raw).hexdigest()==pin
    name=Path(path).stem
    module=type(sys)(name)
    sys.modules[name]=module
    exec(compile(raw,path,"exec"),module.__dict__)
from reply_upload import PublishingDuplex

messages=deque(bytes.fromhex(item) for item in json.load(sys.stdin))
head=json.loads(messages[0])
raw=b"".join(list(messages)[1:])
slot={key:head[key] for key in ("operation","reservation","session","request","field","invocation")}
body=json.loads(raw)
assert body["evidence"]["record"]["fixtureUnicode"].startswith("é"),body
assert body["evidence"]["record"]["fixtureNumber"]==1e-7
class Wire:
    def poll(self,_):
        return bool(messages)
    def recv_bytes(self,cap):
        data=messages.popleft()
        assert 0<len(data)<=cap
        return data
    def send_bytes(self,payload):
        self.payload=payload
class Peer:
    def check_spfc(self,wire,field):
        assert wire is connection and field==slot["field"]
connection=Wire()
work=Path(mkdtemp(prefix="BKL046-upload-byte-fixture-"))
file=work/f"stage-{head['sequence']}-reply.json"
try:
    publisher=PublishingDuplex(None,Peer(),directory=work,custody=None,verify_product=None,
                               nonce=head["nonce"],descriptor_sha256=head["descriptorSha256"])
    publisher._connection=connection
    publisher._spfc[slot["field"]]=(32,"c"*64)
    assert publisher.publish_reply(slot,monotonic()+3,lambda:None)
    assert not messages and file.read_bytes()==raw
    sys.stdout.buffer.write(connection.payload)
finally:
    file.unlink(missing_ok=True)
    work.rmdir()