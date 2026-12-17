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
from time import monotonic
from uuid import uuid4
import xml.etree.ElementTree as ET

def pinned(relative,pin,name):
    path=Path("O:/")/relative
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    module=type(sys)(name)
    module.__file__=str(path)
    sys.modules[name]=module
    exec(compile(raw,str(path),"exec"),module.__dict__)
    return module.__dict__

qt=pinned("BKL046-MARS-DECam-Qt-bifase-20261203/collauda.py",
          "5d12feb5f6eeaead1afa803918b76c0e6ed9716c8fc20e15bc8ece3cf70d1474","qt_fixture")
LocalPipe=pinned("BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
                "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d","pipe_candidate")["LocalPipe"]
peer=pinned("BKL046-MARS-DECam-SPFC-pipe-20261203/attesta.py",
            "59d53120920a94e058340020b2aed63a28b6609a1e5a06b98240b3053cb82587","peer_candidate")
Duplex=pinned("BKL046-MARS-DECam-consenso-pipe-20261203/duplex.py",
              "f40d86a5807d55c04c9ad7c6d295e6427d81202a6eb964f14c6c1473088c4e63","duplex")
Parent=pinned("BKL046-MARS-DECam-produttore-ponte-v347/accettazione-padre.py",
             "87d4d1ba79ac89340a31d23a76b547e8e00b70eaf67c02df5eaa038071c34bac","accettazione_padre")["ParentAcceptance"]
integration=pinned("BKL046-MARS-DECam-sequenza-integrata-v345/integra.py",
                   "52a50360cb27b9b55bea42fcb68060d7995a210795fc3a66c96f779b765c22e6","integration")

custody_code=pinned("BKL046-MARS-DECam-identita-NTFS-20261203/custodia_output.py","34055c22e78753f2c496ca80ef7aeb5fea26be1ca7b1b4d71c6992f935277d90","custodia_output")
ledger_code=pinned("BKL046-MARS-DECam-identita-NTFS-20261203/identita_artefatti.py","a134784805a431bae57458282e81362fd70315785b38995562fad550ba09c10c","identita_artefatti")
spfc=pinned("BKL046-MARS-DECam-identita-NTFS-20261203/spfc_pipe.py","1e260c51636ea6d967e9258d43395caf476b281c0b585d3ec335dbf0f6787991","spfc_pipe")
publisher=pinned("BKL046-MARS-DECam-identita-NTFS-20261203/reply_upload.py","03aff93207908fa4dce568f8318345dd1122bb9a3e8fcc927928281177e491dd","reply_upload")
transport=pinned("BKL046-MARS-DECam-pubblicazione-padre-20261203/trasporto.py","ec283e1392950fd36274cc7db7cf259d16616a4798950565f86a6efc58772f07","trasporto")
windows=pinned("BKL046-MARS-DECam-Gaia-preflight-comune-v1/custodia_gaia.py",
               "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d","windows_io")
safe_path,api=windows["load_windows_io"](Path("O:/BKL051-F06-bootstrap-compose-v1/package"))
import test_sequenza as fixture
from trasporto import encode
verifier=pinned("BKL046-MARS-DECam-profilo-XSPD-20261203/verifica.py",
                "bc6d42c7ad354aa4f347223deef067c3c4655a1f250bd7c3b7de4a506741c88e","verifica")
pinned("BKL046-MARS-DECam-profilo-pipe-20261203/profilo_padre.py",
       "6ca20d92be784e430435a15f742f44e9de827f24448c25ff2ef40b65120ccda2","profilo_padre")
sys.path.insert(0,str(Path(__file__).parent))
from padre import AdmittedDecamParent
profile=Path("O:/BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203")
settings=(profile/"settings-candidata.json").read_bytes()
settings_digest="55c171780d681dc0d0fa22be3b07ce30d022340a682757ce6b536c09e59fa7dd"
assert sha256(settings).hexdigest()==settings_digest
factory=verifier["pinned"](r"C:/Program Files/PixInsight/library/filters.xspd",verifier["FACTORY"])
curve=verifier["implementation"]()
csv=verifier["source_csv"]()
fragment=(profile/"decam-fragment.xspd").read_bytes()
gaia_digest=sha256(encode(json.loads(settings)["gaiaDr3Sp"])).hexdigest()
xml=ET.fromstring(factory)
xml.append(next(ET.fromstring(fragment).iter(curve["FILTER"])))
after=ET.tostring(xml)
xml.remove(next(entry for entry in xml if entry.tag==curve["FILTER"]))
mutated=ET.tostring(xml)
def hash_of(data): return sha256(data).hexdigest()
def ref(data): return dict(byteLength=len(data),sha256=hash_of(data))
def rebind(model,before_digest,after_digest):
    if model is None: return
    if "scope" in model:
        model["scope"]["settingsSha256"]=settings_digest
    if "filterExports" in model:
        model["filterExports"]=dict(baselineCatalogSha256=before_digest,readbackCatalogSha256=after_digest)
    if "configuredGaiaSha256" in model: model["configuredGaiaSha256"]=gaia_digest

child_code=qt["QFILE_CLIENT"].split("for line in sys.stdin.buffer:")[0]+r"""
import json
from hashlib import sha256
for item in json.loads(sys.stdin.buffer.readline()):
    frame=bytes.fromhex(item)
    assert pipe.write(frame)==len(frame) and pipe.flush()
    n=int(bytes(pipe.read(4)),16)
    assert 0<n<=2048
    out=json.loads(bytes(pipe.read(n)))
    assert out["requestSha256"]==sha256(frame).hexdigest() and out["proof"]
for row in sys.stdin.buffer:
    if row==b"finish\n": break
    claim,proof,header,raw,ack,frame,expected=json.loads(row)
    def send(text):
        data=bytes.fromhex(text)
        assert pipe.write(data)==len(data) and pipe.flush()
    def read_exact(expected):
        size=int(bytes(pipe.read(4)),16)
        assert 0<size<=2048 and bytes(pipe.read(size))==bytes.fromhex(expected)
    send(claim)
    read_exact(proof)
    send(header)
    for start in range(0,len(raw),4096):
        send(raw[start:start+4096])
    read_exact(ack)
    send(frame)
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
        args,_=fixture.make("noApprovedCause")
        stop=Event()
        proofs={}
        base=dict(scope_with_nonce,descriptorSha256=descriptor)
        live=lambda _:held.observe()==original
        original_peer=peer["OriginalPeer"](held,launch_facts=original,scope=base,assert_admitted=live)
        def verify_product(slot,data):
            proof=proofs[slot["field"]]
            assert sha256(data).hexdigest()==proof["xisfSha256"]
            return proof
        initial=mutated if case=="bad-baseline" else factory
        for name,value in {"filters-before.xspd":initial,"filters-after.xspd":after,"decam-fragment.xspd":fragment}.items():
            (directory/name).write_bytes(value)
        profile_messages=[
            dict(base,slot=221,schema="BKL046_DECAM_PROFILE_BEFORE_V1",before=ref(initial),fragment=ref(fragment),
                 configuredGaiaSha256=gaia_digest),
            dict(base,slot=221,schema="BKL046_DECAM_PROFILE_AFTER_V1",after=ref(after),baselineCatalogSha256=hash_of(initial)),
            dict(base,slot=221,schema="BKL046_DECAM_PROFILE_CONFIRM_V1",settingsSha256=settings_digest,
                 configuredGaiaSha256=gaia_digest,baselineCatalogSha256=hash_of(initial),
                 readbackCatalogSha256="0"*64 if case=="bad-confirmation" else hash_of(after)),
        ]
        connection=listener.accept(4)
        qt["transmit"](proc,encode([encode(row).hex() for row in profile_messages]))
        parent=AdmittedDecamParent(connection,original_peer,directory=directory,scope=scope,invocations=slots,
                  nonce=base["nonce"],descriptor_sha256=descriptor,settings=settings,settings_sha256=settings_digest,
                  gaia_sha256=gaia_digest,fragment_sha256=hash_of(fragment),factory=factory,csv=csv,curve=curve,
                  verify_product=verify_product,safe_path=safe_path,api=api,assert_live=live,
                  assert_profile_custody=lambda:live(None))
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
                calibration=json.loads(row["calibration"])
                for model in (row["record"],row["modelReadback"],calibration,calibration["xisfReadback"]):
                    rebind(model,hash_of(initial),hash_of(after))
                row["calibration"]=encode(calibration)
                row["record"]["terminalDiagnostic"]=None
                row["record"]["scope"]["spfcReceiptSha256"]=hash_of(row["calibration"])
                if row["modelReadback"]:
                    row["modelReadback"]["scope"]=row["record"]["scope"]
                pins={}
                proofs[field]=row["formatReadback"]
                for key in ("calibration","calibratedImage","console","model"):
                    data=row.pop(key)
                    if data:
                        artifact=directory/f"stage-{n}-{custody_code['ARTIFACTS'][key][0]}"
                        with artifact.open("xb") as f:
                            f.write(b"x"+data[1:] if case=="badArtifact" and n==1 and key=="console" else data)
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
                claim=encode(dict(slot,nonce=base["nonce"],descriptorSha256=descriptor,
                                  schema="BKL046_DECAM_SPFC_CUSTODY_REQUEST_V1",
                                  byteLength=pins["calibratedImage"]["byteLength"],xisfSha256=pins["calibratedImage"]["sha256"]))
                proof=encode(dict(schema="BKL046_DECAM_SPFC_CUSTODY_PROOF_V1",claimSha256=sha256(claim).hexdigest(),
                                  proof=proofs[field]))
                header=encode(dict(slot,sequence=n,nonce=base["nonce"],descriptorSha256=descriptor,
                                  schema="BKL046_DECAM_REPLY_UPLOAD_V1",byteLength=len(reply),replySha256=pin))
                ack=encode(dict(schema="BKL046_DECAM_REPLY_PUBLISHED_V1",sequence=n,replySha256=pin))
                qt["transmit"](proc,encode([data.hex() for data in (claim,proof,header,reply,ack,frame)]+
                                           [expected.hex() if expected is not None else None]))
        with ThreadPoolExecutor(max_workers=1) as pool:
            producer=pool.submit(produce)
            try:
                result=parent.run(profile_seconds=8,stage_seconds=5)
            except ValueError as exc:
                result=str(exc)
            finally:
                stop.set()
                producer.result(timeout=6)
        requests=[field for n,field in enumerate(slots,1) if (directory/f"stage-{n}-request.json").exists()]
        expected={"valid":("NEGATIVE_CAUSE_UNPROVEN",2),"bad-baseline":("DECAM_PROFILE_BASELINE_CHANGED",0),
                  "bad-confirmation":("DECAM_PROFILE_PIPE_MESSAGE",0)}
        try:
            assert (result,len(requests))==expected[case],(case,result,requests)
            if case=="valid":
                qt["transmit"](proc,b"finish")
                assert proc.wait(timeout=5)==0,proc.stderr.read().decode(errors="replace")
                assert proc.stdout.read().splitlines()==[b"ORION_ACCEPTANCE_READ"]
        finally:
            qt["stop"](proc)
            parent.release_original(lambda record:record==scope and proc.poll() is not None)
        return {"case":case,"outcome":result,"requests":requests,"profileConfirmed":case=="valid"}

before=qt["STATE"].read_bytes()
root=Path(mkdtemp(prefix="BKL046-sequenza-pipe-",dir="O:/"))
try:
    cases=[run(case,root) for case in ("valid","bad-baseline","bad-confirmation")]
finally:
    for folder in root.iterdir():
        for item in folder.iterdir():
            item.unlink()
        folder.rmdir()
    root.rmdir()
assert qt["STATE"].read_bytes()==before
print(json.dumps({"cases":cases,"activeSha256":sha256(before).hexdigest(),"qtFixture":True,
                  "artifactCustody":"Win32","scientificInputsSimulated":True,"nativePixInsight":False,
                  "canonicalAdmissionRequested":False},sort_keys=True))