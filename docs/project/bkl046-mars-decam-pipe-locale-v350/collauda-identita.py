from concurrent.futures import ThreadPoolExecutor, TimeoutError
from contextlib import ExitStack
from hashlib import sha256
import json
from multiprocessing.connection import Listener, Client
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

from pipe_locale import LocalPipe
sys.path.insert(0,"O:/BKL046-MARS-DECam-attestazione-processo-v348")
from attesta import OriginalPeer, encode

root=Path(__file__).parent
state=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
original=state.read_bytes()
helper=Path("O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py")
source=helper.read_bytes()
assert sha256(source).hexdigest()=="3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"
api={"__name__":"test_helper"}
exec(compile(source,str(helper),"exec"),api)
child_code=r"""
from multiprocessing.connection import Client
import sys
line=sys.stdin.buffer.readline()
if line:
    with Client(sys.argv[1],family="AF_PIPE") as pipe:
        wire=bytes.fromhex(line.decode())
        if wire:pipe.send_bytes(wire)
        control=sys.stdin.buffer.readline()
        if control.startswith(b"NEXT "):
            pipe.send_bytes(bytes.fromhex(control[5:].decode()))
            sys.stdin.buffer.readline()
"""
def start(pipe):
    return subprocess.Popen([sys.executable,"-I","-S","-B","-u","-c",child_code,pipe],
                            stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)

def run(test):
    endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    scope=dict(operation="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001",reservation=str(uuid4()),
               request=uuid4().hex,nonce=uuid4().hex,descriptorSha256="87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32")
    live=True
    with ExitStack() as stack:
        listener=stack.enter_context(LocalPipe(endpoint))
        original=start(endpoint)
        processes=[original]
        close=lambda: [p.kill() for p in processes if p.poll() is None]
        stack.callback(close)
        handle=stack.enter_context(api["LiveProcess"](original.pid))
        launch=handle.observe()
        assert launch["session"]>0 and Path(launch["exe"])==Path(sys.executable)
        scope["session"]=launch["session"]
        host=OriginalPeer(handle,launch_facts=launch,scope=scope,assert_admitted=lambda _sc:live)
        peer=original
        if test=="otherPid":
            peer=start(endpoint)
            processes.append(peer)
            with api["LiveProcess"](peer.pid) as other:
                assert other.observe()["exe"]==launch["exe"] and other.observe()["session"]==launch["session"]
        reply=sha256(b"orion evidence").hexdigest()
        body=dict(scope,field="Orion",invocation="Orion-run",schema="BKL046_DECAM_ORIGINAL_OUTPUT_FRAME_V1",
                  sequence=1,replySha256=reply)
        if test=="altered":
            body["nonce"]="0"*32
        if test=="noAdmission":
            live=False
        message=b"x"*4097 if test=="oversize" else (b"" if test=="silent" else encode(body))
        with ThreadPoolExecutor(max_workers=1) as pool:
            incoming=pool.submit(listener.accept,3)
            peer.stdin.write(message.hex().encode()+b"\n")
            peer.stdin.flush()
            try:
                connection=incoming.result(timeout=5)
            except TimeoutError:
                listener.close()
                raise
            with connection:
                try:
                    pin=host.authenticate(connection,field="Orion",invocation="Orion-run",reply_sha256=reply,seconds=.2)
                except ValueError as exc:
                    expected={"otherPid":"DECAM_PIPE_WRONG_CLIENT","altered":"DECAM_PIPE_FRAME_BINDING",
                              "noAdmission":"DECAM_PIPE_ADMISSION","silent":"DECAM_PIPE_DEADLINE","oversize":"DECAM_LOCAL_PIPE_FRAME_CAP"}
                    assert str(exc)==expected[test],exc
                else:
                    assert test=="valid" and pin==sha256(message).hexdigest()
                if test=="valid":
                    second=sha256(b"m20 evidence").hexdigest()
                    second_wire=encode(dict(body,field="M20",invocation="M20-run",sequence=2,replySha256=second))
                    peer.stdin.write(b"NEXT "+second_wire.hex().encode()+b"\n")
                    peer.stdin.flush()
                    got=host.authenticate(connection,field="M20",invocation="M20-run",reply_sha256=second,seconds=.2)
                    assert got==sha256(second_wire).hexdigest()
                try:
                    host.authenticate(connection,field="Orion",invocation="Orion-run",reply_sha256=reply,seconds=.2)
                except ValueError as exc:
                    assert str(exc)=="DECAM_PIPE_ORDER",exc
                else:
                    raise AssertionError("Replay accepted")
            peer.stdin.write(b"finish\n")
            peer.stdin.flush()
            assert peer.wait(timeout=5)==0,peer.stderr.read()
        if original.poll() is None:
            original.stdin.close()
            assert original.wait(timeout=5)==0
        # A held process handle still identifies the original after exit as terminal.
        try:
            handle.observe()
        except ValueError as exc:
            assert str(exc)=="MARS_PROCESS_NOT_LIVE"
        else:
            raise AssertionError("Process was treated as live after exit")
    return test

fixtures=[run(n) for n in ("valid","otherPid","altered","noAdmission","silent","oversize")]
assert state.read_bytes()==original
packet={"schema":"BKL046_MARS_DECAM_BOUNDED_PIPE_PEER_TEST_V1","cases":fixtures,
        "realProcessHandles":True,"bothStagesAuthenticated":True,"sameAccountImageAndSessionPeerRejected":True,
        "simulatedAdmission":True,"canonicalRegistryUnchanged":True,"nativePjsrTransportVerified":False,
        "pixInsightStarted":False,"scientificClosures":0}
raw=(json.dumps(packet,indent=2,sort_keys=True)+"\n").encode()
with Path(sys.argv[1]).open("xb") as f:
    f.write(raw)
print(sha256(raw).hexdigest())