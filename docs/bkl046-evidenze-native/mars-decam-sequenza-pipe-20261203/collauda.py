from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from threading import Event
from time import monotonic
from uuid import uuid4

def pinned(relative,pin,name):
    path=Path("O:/")/relative
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    scope={"__name__":name,"__file__":str(path)}
    exec(compile(raw,str(path),"exec"),scope)
    return scope

qt=pinned("BKL046-MARS-DECam-Qt-bifase-20261203/collauda.py",
          "5d12feb5f6eeaead1afa803918b76c0e6ed9716c8fc20e15bc8ece3cf70d1474","qt_fixture")
LocalPipe=pinned("BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
                "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d","pipe_candidate")["LocalPipe"]
peer=pinned("BKL046-MARS-DECam-consenso-pipe-20261203/attesta.py",
            "b6bea62e656d5a5acce6999809924c31bd82e675372889c27cf1fd2a7791cd87","peer_candidate")
Duplex=pinned("BKL046-MARS-DECam-consenso-pipe-20261203/duplex.py",
              "f40d86a5807d55c04c9ad7c6d295e6427d81202a6eb964f14c6c1473088c4e63","duplex")["DuplexAttestation"]
Parent=pinned("BKL046-MARS-DECam-produttore-ponte-v347/accettazione-padre.py",
             "87d4d1ba79ac89340a31d23a76b547e8e00b70eaf67c02df5eaa038071c34bac","parent")["ParentAcceptance"]
integration=pinned("BKL046-MARS-DECam-sequenza-integrata-v345/integra.py",
                   "52a50360cb27b9b55bea42fcb68060d7995a210795fc3a66c96f779b765c22e6","integration")
custody_code=pinned("BKL046-MARS-DECam-custodia-output-v346/custodia_output.py",
                    "d024950242be1cd875905e081035b4cec3a2bd43f45d29708413595f622911d3","custody")
windows=pinned("BKL046-MARS-DECam-Gaia-preflight-comune-v1/custodia_gaia.py",
               "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d","windows_io")
safe_path,api=windows["load_windows_io"](Path("O:/BKL051-F06-bootstrap-compose-v1/package"))
import test_sequenza as fixture
from trasporto import encode

child_code=qt["QFILE_CLIENT"].split("for line in sys.stdin.buffer:")[0]+r"""
import json
for row in sys.stdin.buffer:
    if row==b"finish\n": break
    frame,expected=json.loads(row)
    data=bytes.fromhex(frame)
    assert pipe.write(data)==len(data) and pipe.flush()
    if expected is not None:
        size=int(bytes(pipe.read(4)),16)
        assert 0<size<=2048
        assert bytes(pipe.read(size))==bytes.fromhex(expected)
        print("ORION_ACCEPTANCE_READ",flush=True)
pipe.close()
"""

def run(case,root):
    endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    directory=root/str(uuid4())
    directory.mkdir()
    with ExitStack() as stack:
        listener=stack.enter_context(LocalPipe(endpoint))
        listener.begin_accept()
        proc=subprocess.Popen([sys.executable,"-I","-S","-B","-u","-c",child_code,str(qt["RUNTIME"]),endpoint],
                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        stack.callback(qt["stop"],proc)
        held=stack.enter_context(qt["identity"](proc.pid))
        original=held.observe()
        scope=dict(operation=integration["OPERATION"],reservation=directory.name,session=original["session"],
                   request="fixture-"+uuid4().hex)
        scope_with_nonce=dict(scope,nonce=uuid4().hex)
        descriptor=integration["DESCRIPTOR_SHA256"]
        slots={field:field+"-fixture" for field in ("Orion","M20")}
        fixture.BASE=scope
        fixture.SLOTS=slots
        args,_=fixture.make("positiveModelMissing" if case=="badModel" else None)
        stop=Event()
        collected={}
        approvals=[]
        base=dict(scope_with_nonce,descriptorSha256=descriptor)
        live=lambda _:held.observe()==original
        original_peer=peer["OriginalPeer"](held,launch_facts=original,scope=base,assert_admitted=live)
        duplex=Duplex(listener,original_peer,nonce=base["nonce"],descriptor_sha256=descriptor)
        def publish(packet):
            if case=="acceptanceUnavailable":
                return False
            ok=duplex.publish_acceptance(packet)
            approvals.append(dict(packet))
            return ok
        acceptance=Parent(scope=scope,nonce=base["nonce"],descriptor_sha256=descriptor,slots=slots,
                          authenticate=duplex.authenticate,publish=publish)
        custody=custody_code["HeldArtifacts"](directory,scope=scope,invocations=slots,safe_path=safe_path,api=api,
                     assert_live=live,attested_identity=lambda slot,name,size,pin:collected[slot["field"]][name])
        mailbox=integration["bind_mailbox"](directory,scope=scope_with_nonce,request=scope["request"],slots=slots,
              descriptor_sha256=descriptor,observer=lambda _:live(None),
              authenticate=acceptance.authenticate_reply,read_artifact=custody.read)
        def produce():
            for n,field in enumerate(slots,1):
                req=directory/f"stage-{n}-request.json"
                deadline=monotonic()+5
                while not req.exists():
                    if stop.wait(.01): return
                    assert monotonic()<deadline
                wire=req.read_bytes()
                slot=json.loads(wire)["scope"]
                row=args["acquire"](slot)
                pins={}
                collected[field]={}
                for key in ("calibration","calibratedImage","console","model"):
                    data=row.pop(key)
                    if data:
                        artifact=directory/f"stage-{n}-{custody_code['ARTIFACTS'][key][0]}"
                        with artifact.open("xb") as f:
                            f.write(b"x"+data[1:] if case=="badArtifact" and n==1 and key=="console" else data)
                        collected[field][key]=custody_code["identity"](artifact)
                        pins[key]=dict(byteLength=len(data),sha256=sha256(data).hexdigest())
                for key in ("startUtc","endUtc"):
                    row[key]=row[key].isoformat()
                reply=encode(dict(schema="BKL046_DECAM_STAGE_REPLY_V1",scope=slot,nonce=base["nonce"],
                             descriptorSha256=descriptor,sequence=n,requestSha256=sha256(wire).hexdigest(),
                             artifacts=pins,evidence=row))
                pin=sha256(reply).hexdigest()
                frame=peer["encode"](dict(base,field=field,invocation=slots[field],sequence=n,replySha256=pin,
                                   schema="BKL046_DECAM_ORIGINAL_OUTPUT_FRAME_V1"))
                expected=peer["encode"](dict(base,replySha256=pin,decision="MODEL_REVIEWED",stage=1,nextStage=2)) if n==1 else None
                path=directory/f"stage-{n}-reply.tmp"
                with path.open("xb") as f: f.write(reply)
                path.rename(directory/f"stage-{n}-reply.json")
                qt["transmit"](proc,encode([frame.hex(),expected.hex() if expected is not None else None]))
        with ThreadPoolExecutor(max_workers=1) as pool:
            producer=pool.submit(produce)
            try:
                result=integration["DecamSequence"]().execute(session_scope=scope,invocations=slots,spectral=args["spectral"],
                      acquire=lambda slot:acceptance.acquire(slot,mailbox,seconds=4),
                      assert_live=live,assert_custody=custody.verify_stage)
            except ValueError as exc:
                result=str(exc)
            finally:
                stop.set()
                producer.result(timeout=6)
        requests=[field for n,field in enumerate(slots,1) if (directory/f"stage-{n}-request.json").exists()]
        expected={"valid":("NEGATIVE_COVERAGE_DIAGNOSTIC_PASS",2,1),"badModel":("NO_VALID_POSITIVE",1,0),
                  "badArtifact":("DECAM_ARTIFACT_READBACK",1,0),
                  "acceptanceUnavailable":("DECAM_PARENT_ACCEPTANCE_PUBLICATION",1,0)}
        assert (result,len(requests),len(approvals))==expected[case],(case,result,requests,approvals)
        if case=="valid":
            qt["transmit"](proc,b"finish")
            assert proc.wait(timeout=5)==0,proc.stderr.read().decode(errors="replace")
            assert proc.stdout.read().splitlines()==[b"ORION_ACCEPTANCE_READ"]
        else:
            qt["stop"](proc)
        custody.release_original(lambda record:record==scope and proc.poll() is not None)
        return {"case":case,"outcome":result,"requests":requests,"acceptances":len(approvals)}

before=qt["STATE"].read_bytes()
root=Path(mkdtemp(prefix="BKL046-sequenza-pipe-",dir="O:/"))
cases=[run(case,root) for case in ("valid","badModel","badArtifact","acceptanceUnavailable")]
assert qt["STATE"].read_bytes()==before
print(json.dumps({"cases":cases,"activeSha256":sha256(before).hexdigest(),"qtFixture":True,
                  "artifactCustody":"Win32","scientificInputsSimulated":True,"nativePixInsight":False,
                  "canonicalAdmissionRequested":False},sort_keys=True))