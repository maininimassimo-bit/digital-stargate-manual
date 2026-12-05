from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from threading import Event
from time import monotonic, sleep
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).parent))
from attesta_risposta import ReplyAttestation
import pipe_locale

def pinned(path,pin):
    data=Path(path).read_bytes()
    assert sha256(data).hexdigest()==pin
    scope={"__name__":"fixture_dependency","__file__":path}
    exec(compile(data,path,"exec"),scope)
    return scope

qt=pinned("O:/BKL046-MARS-DECam-Qt-bifase-20261203/collauda.py",
          "5d12feb5f6eeaead1afa803918b76c0e6ed9716c8fc20e15bc8ece3cf70d1474")
transport=pinned("O:/BKL046-MARS-DECam-trasporto-R4-v1/trasporto.py",
                 "c9ce5c99115285f445029dc891b9b978b31f568aadeff3112cde34e200c766cf")
encode=transport["encode"]
child_code=qt["QFILE_CLIENT"].replace("import sys","import sys, json\nfrom pathlib import Path",1).replace(
    "frame=bytes.fromhex(line.decode())",
    """slot,reply,wire=json.loads(line)
    target=Path(sys.argv[3])/("stage-"+str(slot)+"-reply.json")
    tmp=target.with_suffix(".writing")
    with tmp.open("xb") as f: f.write(bytes.fromhex(reply))
    tmp.rename(target)
    frame=bytes.fromhex(wire)""")
artifacts={"calibration":b"synthetic calibration","calibratedImage":b"synthetic calibrated image","console":b"synthetic console"}
pins={key:dict(byteLength=len(data),sha256=sha256(data).hexdigest()) for key,data in artifacts.items()}

connect_codes=[]
real_complete=pipe_locale.complete
def observed_complete(operation,milliseconds):
    result=real_complete(operation,milliseconds)
    connect_codes.append(result[1])
    return result
pipe_locale.complete=observed_complete

def trial(case,root):
    endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    directory=root/case
    directory.mkdir()
    with ExitStack() as stack:
        listener=stack.enter_context(pipe_locale.LocalPipe(endpoint))
        listener.begin_accept()
        child=subprocess.Popen([sys.executable,"-I","-S","-B","-u","-c",child_code,
                                str(qt["RUNTIME"]),endpoint,str(directory)],
                               stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        stack.callback(qt["stop"],child)
        held=stack.enter_context(qt["identity"](os.getpid() if case=="wrong-pid" else child.pid))
        original=held.observe()
        common=dict(operation=qt["OPERATION"],reservation=str(uuid4()),request=uuid4().hex,session=original["session"])
        scope=dict(common,nonce=uuid4().hex,descriptorSha256=qt["DESCRIPTOR"])
        witness=qt["api"]["OriginalPeer"](held,launch_facts=original,scope=scope,assert_admitted=lambda _:True)
        auth=ReplyAttestation(listener,witness)
        collected=[]
        def artifacts_reader(slot,name,count,pin):
            collected.append((slot["field"],name))
            return artifacts[name]
        mailbox=transport["DecamMailbox"](directory,nonce=scope["nonce"],descriptor_sha256=qt["DESCRIPTOR"],
                    live=lambda _:True,authenticate=auth.authenticate,read_artifact=artifacts_reader)
        slots=[dict(common,field=field,invocation=field+"-fixture") for field in ("Orion","M20")]
        stopped=Event()
        def produce():
            for n,slot in enumerate(slots,1):
                req=directory/f"stage-{n}-request.json"
                deadline=monotonic()+5
                while not req.exists():
                    if stopped.wait(.01): return
                    assert monotonic()<deadline
                requested=req.read_bytes()
                evidence={"record":{},"modelReadback":None,"startUtc":"2026-01-01T00:00:00+00:00",
                          "endUtc":"2026-01-01T00:00:01+00:00","nativeOutcome":"TEST_ONLY","formatReadback":{}}
                raw=encode(dict(schema="BKL046_DECAM_STAGE_REPLY_V1",scope=slot,nonce=scope["nonce"],
                               descriptorSha256=qt["DESCRIPTOR"],sequence=n,requestSha256=sha256(requested).hexdigest(),
                               artifacts=pins,evidence=evidence))
                pin=sha256(raw).hexdigest()
                if case==f"altered-{slot['field']}":
                    evidence["nativeOutcome"]="ALTERED_AFTER_ATTESTATION"
                    raw=encode(dict(json.loads(raw),evidence=evidence))
                wire=qt["api"]["encode"](dict(scope,field=slot["field"],invocation=slot["invocation"],
                       schema="BKL046_DECAM_ORIGINAL_OUTPUT_FRAME_V1",sequence=n,replySha256=pin))
                qt["transmit"](child,encode([n,raw.hex(),wire.hex()]))
        accepted=[]
        with ThreadPoolExecutor(max_workers=1) as pool:
            producer=pool.submit(produce)
            try:
                for slot in slots:
                    row=mailbox.acquire(slot,seconds=5)
                    assert row["nativeOutcome"]=="TEST_ONLY"
                    accepted.append(slot["field"])
            except ValueError as exc:
                expected={"altered-Orion":"DECAM_PIPE_FRAME_BINDING","altered-M20":"DECAM_PIPE_FRAME_BINDING",
                          "wrong-pid":"DECAM_PIPE_WRONG_CLIENT"}
                assert str(exc)==expected.get(case),(case,str(exc),connect_codes)
            finally:
                stopped.set()
                producer.result(timeout=6)
        assert accepted=={"success":["Orion","M20"],"altered-Orion":[],"altered-M20":["Orion"],"wrong-pid":[]}[case]
        assert [x[0] for x in collected]==[f for f in accepted for _ in artifacts]
        assert mailbox.retained is (case!="success")
        qt["transmit"](child,b"finish")
        assert child.wait(timeout=5)==0,child.stderr.read().decode(errors="replace")
        return {"case":case,"accepted":accepted,"artifactReads":len(collected),"mailboxRetained":mailbox.retained}

with pipe_locale.LocalPipe(r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex) as no_client:
    no_client.begin_accept()
with pipe_locale.LocalPipe(r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex) as timeout:
    timeout.begin_accept()
    try:
        timeout.accept(.05)
    except TimeoutError:
        pass
    else:
        raise AssertionError("Unexpected client")
base=Path(mkdtemp(prefix="BKL046-mailbox-pipe-",dir="O:/"))
before=qt["STATE"].read_bytes()
results=[trial(case,base) for case in ("success","altered-Orion","altered-M20","wrong-pid")]
assert qt["STATE"].read_bytes()==before
assert connect_codes and all(code==0 for code in connect_codes), connect_codes
print(json.dumps({"connectPostedBeforeChildCases":len(results),"cases":results,"activeSha256":sha256(before).hexdigest(),"nativePixInsight":False,
                  "canonicalAdmissionRequested":False,"pendingCloseAndTimeoutVerified":True,"fixtureArtifacts":True},sort_keys=True))