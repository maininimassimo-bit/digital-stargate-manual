from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from time import monotonic,sleep
from uuid import uuid4

here=Path(__file__).parent
sys.path.insert(0,str(here))
from trasporto import DecamMailbox,encode

def pinned(path,pin,name):
    raw=Path(path).read_bytes()
    assert sha256(raw).hexdigest()==pin
    module=type(sys)(name)
    module.__file__=path
    exec(compile(raw,path,"exec"),module.__dict__)
    return module

qt=pinned("O:/BKL046-MARS-DECam-Qt-bifase-20261203/collauda.py",
          "5d12feb5f6eeaead1afa803918b76c0e6ed9716c8fc20e15bc8ece3cf70d1474","qt")
LocalPipe=pinned("O:/BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
             "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d","pipe_candidate").LocalPipe
sys.modules["duplex"]=pinned("O:/BKL046-MARS-DECam-consenso-pipe-20261203/duplex.py",
                           "f40d86a5807d55c04c9ad7c6d295e6427d81202a6eb964f14c6c1473088c4e63","duplex")
sys.modules["spfc_pipe"]=pinned("O:/BKL046-MARS-DECam-SPFC-pipe-20261203/spfc_pipe.py",
    "c48af3049b5a66e6bd86d46c5b0b44da418e2d58f8812f5eee2f6c48d11258df","spfc_pipe")
from reply_upload import PublishingDuplex
OriginalPeer=pinned("O:/BKL046-MARS-DECam-SPFC-pipe-20261203/attesta.py","59d53120920a94e058340020b2aed63a28b6609a1e5a06b98240b3053cb82587","peer").OriginalPeer

child=qt.QFILE_CLIENT.split("for line in sys.stdin.buffer:")[0]+r"""
import json
from pathlib import Path
claim,proof,head,reply,ack,frame,collision=json.loads(sys.stdin.buffer.readline())
claim=bytes.fromhex(claim)
assert pipe.write(claim)==len(claim) and pipe.flush()
size=int(bytes(pipe.read(4)),16)
assert 0<size<=2048 and bytes(pipe.read(size))==bytes.fromhex(proof)
path=Path(sys.argv[3])/"stage-1-reply.json"
if collision:
    with path.open("xb") as f: f.write(b"existing reply")
for message in [bytes.fromhex(head)]+[bytes.fromhex(reply[i:i+4096]) for i in range(0,len(reply),4096)]:
    assert pipe.write(message)==len(message) and pipe.flush()
size=int(bytes(pipe.read(4)),16)
assert 0<size<=2048 and bytes(pipe.read(size))==bytes.fromhex(ack)
assert path.read_bytes()==bytes.fromhex(reply)
frame=bytes.fromhex(frame)
assert pipe.write(frame)==len(frame) and pipe.flush()
assert sys.stdin.buffer.readline()==b"finish\n"
pipe.close()
"""
artifacts={"calibration":b"calibration fixture","calibratedImage":b"XISF fixture","console":b"console fixture"}
pins={key:dict(byteLength=len(data),sha256=sha256(data).hexdigest()) for key,data in artifacts.items()}

def run(case,root):
    endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    directory=root/case
    directory.mkdir()
    with ExitStack() as stack:
        listener=stack.enter_context(LocalPipe(endpoint))
        listener.begin_accept()
        proc=subprocess.Popen([sys.executable,"-I","-S","-B","-u","-c",child,str(qt.RUNTIME),endpoint,str(directory)],
                             stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        stack.callback(qt.stop,proc)
        held=stack.enter_context(qt.identity(proc.pid))
        original=held.observe()
        scope=dict(operation=qt.OPERATION,reservation=str(uuid4()),request=uuid4().hex,session=original["session"])
        slot=dict(scope,field="Orion",invocation="Orion-fixture")
        base=dict(scope,nonce=uuid4().hex,descriptorSha256=qt.DESCRIPTOR)
        verified=[]
        class CustodyFixture:
            def verify_before_mgc(self,actual_slot,size,pin,verify):
                assert actual_slot==slot
                assert (size,pin)==tuple(pins["calibratedImage"][k] for k in ("byteLength","sha256"))
                verified.append(actual_slot["field"])
                return verify(actual_slot)
        proof=dict(field="Orion",xisfSha256=pins["calibratedImage"]["sha256"],samplesCompared=8376324)
        peer=OriginalPeer(held,launch_facts=original,scope=base,assert_admitted=lambda _:True)
        auth=PublishingDuplex(listener,peer,directory=directory,custody=CustodyFixture(),verify_product=lambda _:proof,
                        nonce=base["nonce"],descriptor_sha256=qt.DESCRIPTOR)
        reads=[]
        def read_artifact(_slot,name,_size,_pin):
            reads.append(name)
            return artifacts[name]
        mailbox=DecamMailbox(directory,nonce=base["nonce"],descriptor_sha256=qt.DESCRIPTOR,live=lambda _:True,
                   before_reply=auth.before_reply,publish_reply=auth.publish_reply,authenticate=auth.authenticate,read_artifact=read_artifact)
        def feed():
            request=directory/"stage-1-request.json"
            end=monotonic()+3
            while not request.exists():
                assert monotonic()<end
                sleep(.01)
            body=json.loads(request.read_bytes())
            assert body["scope"]==slot
            claim=encode(dict(slot,nonce=base["nonce"],
                              descriptorSha256=qt.DESCRIPTOR,schema="BKL046_DECAM_SPFC_CUSTODY_REQUEST_V1",
                              byteLength=pins["calibratedImage"]["byteLength"],xisfSha256=proof["xisfSha256"]))
            result=encode(dict(schema="BKL046_DECAM_SPFC_CUSTODY_PROOF_V1",claimSha256=sha256(claim).hexdigest(),proof=proof))
            final_pins=dict(pins)
            if case=="changed-final-pin":
                final_pins["calibratedImage"]=dict(pins["calibratedImage"],sha256="0"*64)
            evidence=dict(record={"fixturePad":"x"*5500},modelReadback=None,startUtc="2026-01-01T00:00:00+00:00",
                          endUtc="2026-01-01T00:00:01+00:00",nativeOutcome="FIXTURE",formatReadback=proof)
            reply=encode(dict(scope=slot,schema="BKL046_DECAM_STAGE_REPLY_V1",sequence=1,nonce=base["nonce"],
                             descriptorSha256=qt.DESCRIPTOR,requestSha256=sha256(request.read_bytes()).hexdigest(),
                             artifacts=final_pins,evidence=evidence))
            framed=encode(dict(base,field="Orion",invocation=slot["invocation"],sequence=1,
                              schema="BKL046_DECAM_ORIGINAL_OUTPUT_FRAME_V1",replySha256=sha256(reply).hexdigest()))
            digest=sha256(reply).hexdigest()
            assert 4096<len(reply)<=65536
            head=encode(dict(slot,sequence=1,nonce=base["nonce"],descriptorSha256=qt.DESCRIPTOR,
                        schema="BKL046_DECAM_REPLY_UPLOAD_V1",byteLength=len(reply),
                        replySha256="0"*64 if case=="wrong-digest" else digest))
            ack=encode(dict(schema="BKL046_DECAM_REPLY_PUBLISHED_V1",sequence=1,replySha256=digest))
            qt.transmit(proc,encode([data.hex() for data in (claim,result,head,reply,ack,framed)]+[case=="collision"]))
        with ThreadPoolExecutor(max_workers=1) as pool:
            producer=pool.submit(feed)
            try:
                assert mailbox.acquire(slot,seconds=4)["nativeOutcome"]=="FIXTURE"
            except FileExistsError:
                assert case=="collision"
            except ValueError as exc:
                expected={"wrong-digest":"DECAM_REPLY_PUBLICATION_DIGEST","changed-final-pin":"DECAM_SPFC_PIPE_FINAL_PIN"}
                assert str(exc)==expected.get(case),(case,exc)
            else:
                assert case=="success"
            finally:
                producer.result(timeout=5)
        if case in ("success","changed-final-pin"):
            qt.transmit(proc,b"finish")
            assert proc.wait(timeout=5)==0,proc.stderr.read().decode(errors="replace")
        assert len(verified)==1
        target=directory/"stage-1-reply.json"
        if case=="collision":
            assert target.read_bytes()==b"existing reply"
        if case=="wrong-digest":
            assert not target.exists()
        assert not (directory/"stage-1-reply.incoming").exists()
        assert len(reads)==(3 if case=="success" else 0)
        return dict(case=case,preMgcVerifications=len(verified),finalReads=len(reads),retained=mailbox.retained)

before=qt.STATE.read_bytes()
root=Path(mkdtemp(prefix="BKL046-spfc-pipe-",dir="O:/"))
rows=[run(case,root) for case in ("success","wrong-digest","collision","changed-final-pin")]
assert qt.STATE.read_bytes()==before
print(json.dumps(dict(cases=rows,multiframeUpload=True,qtFixture=True,custodyFixture=True,nativePixInsight=False,
                      canonicalAdmissionRequested=False,activeSha256=sha256(before).hexdigest()),sort_keys=True))