from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).parent))
from duplex import DuplexAttestation
from attesta import OriginalPeer, encode

def pinned(path,pin):
    data=Path(path).read_bytes()
    assert sha256(data).hexdigest()==pin
    scope={"__name__":"fixture_dependency","__file__":path}
    exec(compile(data,path,"exec"),scope)
    return scope

qt=pinned("O:/BKL046-MARS-DECam-Qt-bifase-20261203/collauda.py",
          "5d12feb5f6eeaead1afa803918b76c0e6ed9716c8fc20e15bc8ece3cf70d1474")
LocalPipe=pinned("O:/BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
                "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d")["LocalPipe"]
Parent=pinned("O:/BKL046-MARS-DECam-produttore-ponte-v347/accettazione-padre.py",
             "87d4d1ba79ac89340a31d23a76b547e8e00b70eaf67c02df5eaa038071c34bac")["ParentAcceptance"]
child=qt["QFILE_CLIENT"].split("for line in sys.stdin.buffer:")[0]+r"""
import json
orion,expected,m20=json.loads(sys.stdin.buffer.readline())
first=bytes.fromhex(orion)
assert pipe.write(first)==len(first) and pipe.flush()
boundary=bytes(pipe.read(4))
size=int(boundary,16)
assert 0<size<=2048
acceptance=bytes(pipe.read(size))
assert acceptance==bytes.fromhex(expected),(acceptance,expected)
second=bytes.fromhex(m20)
assert pipe.write(second)==len(second) and pipe.flush()
assert sys.stdin.buffer.readline()==b"finish\n"
pipe.close()
"""

def run(case):
    endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    with ExitStack() as stack:
        listener=stack.enter_context(LocalPipe(endpoint))
        listener.begin_accept()
        proc=subprocess.Popen([sys.executable,"-I","-S","-B","-u","-c",child,str(qt["RUNTIME"]),endpoint],
                             stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        stack.callback(qt["stop"],proc)
        held=stack.enter_context(qt["identity"](proc.pid))
        original=held.observe()
        scope=dict(operation=qt["OPERATION"],reservation=str(uuid4()),request=uuid4().hex,session=original["session"])
        nonce=uuid4().hex
        descriptor=qt["DESCRIPTOR"]
        base=dict(scope,nonce=nonce,descriptorSha256=descriptor)
        invocations={field:field+"-fixture" for field in ("Orion","M20")}
        active=True
        witness=OriginalPeer(held,launch_facts=original,scope=base,assert_admitted=lambda _:active)
        duplex=DuplexAttestation(listener,witness,nonce=nonce,descriptor_sha256=descriptor)
        forwarded=[]
        def publish(packet):
            if case=="wrong-sha":
                packet=dict(packet,replySha256="0"*64)
            if case=="admission-lost":
                nonlocal active
                active=False
            result=duplex.publish_acceptance(packet)
            forwarded.append(dict(packet))
            return result
        parent=Parent(scope=scope,nonce=nonce,descriptor_sha256=descriptor,slots=invocations,
                      authenticate=duplex.authenticate,publish=publish)
        orion,m20=(dict(scope,field=field,invocation=invocations[field]) for field in invocations)
        raws=[encode({"reply":field}) for field in invocations]
        digests=[sha256(raw).hexdigest() for raw in raws]
        frames=[encode(dict(base,field=field,invocation=invocations[field],schema="BKL046_DECAM_ORIGINAL_OUTPUT_FRAME_V1",
                            replySha256=pin,sequence=n)) for n,(field,pin) in enumerate(zip(invocations,digests),1)]
        expected=encode(dict(base,replySha256=digests[0],decision="MODEL_REVIEWED",stage=1,nextStage=2))
        qt["transmit"](proc,encode([frames[0].hex(),expected.hex(),frames[1].hex()]))
        assert parent.authenticate_reply(orion,raws[0])
        class Mailbox:
            sequence=1
            def live(self,_slot):
                return True
            def acquire(self,slot,*,seconds):
                assert slot==m20 and seconds==2 and len(forwarded)==1
                return parent.authenticate_reply(m20,raws[1])
        try:
            assert parent.acquire(m20,Mailbox(),seconds=2)
        except ValueError as exc:
            assert str(exc)=={"wrong-sha":"DECAM_DUPLEX_CONTINUATION_BINDING",
                             "admission-lost":"DECAM_PIPE_ADMISSION"}[case]
        else:
            assert case=="success"
            qt["transmit"](proc,b"finish")
            assert proc.wait(timeout=5)==0,proc.stderr.read().decode(errors="replace")
        assert len(forwarded)==int(case=="success")
        return {"case":case,"orionAuthenticated":True,"acceptanceSent":bool(forwarded),
                "m20Authenticated":case=="success"}

before=qt["STATE"].read_bytes()
cases=[run(case) for case in ("success","wrong-sha","admission-lost")]
assert qt["STATE"].read_bytes()==before
print(json.dumps({"cases":cases,"activeSha256":sha256(before).hexdigest(),"canonicalAdmissionRequested":False,
                  "nativePixInsight":False,"qtFixture":True},sort_keys=True))