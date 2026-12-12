from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import shutil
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
if len(sys.argv)>3:
    parent_invocation=sys.argv[3:]
    del sys.argv[3:]
else:
    parent_invocation=[]
import test_sequenza as fixture
from trasporto import encode
verifier=pinned("BKL046-MARS-DECam-profilo-XSPD-20261203/verifica.py",
                "bc6d42c7ad354aa4f347223deef067c3c4655a1f250bd7c3b7de4a506741c88e","verifica")
pinned("BKL046-MARS-DECam-profilo-pipe-20261203/profilo_padre.py",
       "6ca20d92be784e430435a15f742f44e9de827f24448c25ff2ef40b65120ccda2","profilo_padre")
sys.path.insert(0,str(Path(__file__).parent))
pinned("BKL046-MARS-DECam-ricevuta-terminale-20261203/terminale.py",
       "5f5ca8a1d256ced8f51e56917959fdf408c86551d5ff79039007c1cacf7b395d","terminale")
AdmittedDecamParent=pinned("BKL046-MARS-DECam-ricevuta-terminale-20261203/padre.py",
       "17d5f80dd7ae04fc1e598fe612733f60c483d876673f11bb7768127b3326b6e0","padre_terminale")["AdmittedDecamParent"]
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


from contextlib import contextmanager
from time import time_ns

candidato=Path('O:/BKL046-MARS-DECam-startup-custodito-20261203')
sys.path.insert(0,str(candidato))
from ciclo import DecamAttempt
sys.path.pop(0)
from functools import partial
from testimone import GUI, close_fixture
from canale_firmato import SignedBroker
sys.path.insert(0,"O:/BKL046-MARS-DECam-chiusura-custodita-20261203")
import chiusura as close_candidate
sys.path.pop(0)
closer=close_candidate.__dict__
window_tool=pinned("BKL046-MARS-DECam-Gaia-chiusura-v1/chiusura_gaia.py",
              "ac768b12adf54a5655de8ba362e8ccddcfd85733a15e7f8133f13939c4019afe","window_tool")
bind=pinned("BKL046-MARS-DECam-vincolo-tentativo-20261203/lega.py","3c98444416f0acc6edb114b3bbe1fe6375d37cc357e95a3664081b409257f408","bind")
render=pinned("BKL046-MARS-DECam-assemblaggio-profilo-20261203/assembla.py","55aa3f0b60e656797c2a3762f1f94366a53b796a07fb19131ae2cceac22f800f","render")
sys.path.insert(0,"O:/BKL046-MARS-DECam-startup-custodito-20261203")
import avvio as prepared_launch
sys.path.pop(0)
launch=prepared_launch.__dict__
preferences=pinned("BKL046-MARS-DECam-Gaia-preferenze-v1/custodia_preferenze.py","a42f265700132f4d679cdbcc598a2c37065c737596854e8e5ada3babb07f7bde","preferences")
open_locks,_=preferences["load_windows_locks"](Path("O:/BKL051-F06-bootstrap-compose-v1/package"))
pinned("BKL046-Stream34-candidata-local-v11/h002_fresh_header_owned_operation_failure_candidate_h_v1.py","e2773a96326a128a190a373af1400755506e8f93e5fff48261b3f62bedb34716","h002_fresh_header_owned_operation_failure_candidate_h_v1")
OriginalChildCustody=pinned("BKL046-Stream34-candidata-local-v11/h002_fresh_header_original_child_custody_candidate_h_v2.py","869a3d227b51921ba34d46e0d59588055d0a0228188bd5a6a379ffefe3a7dac6","original_child")["OriginalChildCustody"]
plan=(Path("O:/BKL046-MARS-DECam-ingressi-piano-20261203")/"piano-candidato.json").read_bytes()
with qt["identity"](os.getpid()) as current:
    parent_identity=current.observe()

def produce(case,directory,slots,stop,args,initial,proofs,base,descriptor,proc):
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


def run(case,work,lease):
    full=lease["scope"]
    ack=lease["ack"]
    grant=lease["grant"]
    guardian_pid=lease["guardianPid"]
    registry=Path(lease["state"])
    reservation=full["reservation"]
    root=work
    directory=root/reservation
    assert (full["session"],full["originalParentFiletime"],full["originalParentPid"]) == (
           parent_identity["session"],parent_identity["creationFiletime"],os.getpid())
    request="fixture-"+uuid4().hex
    scope=dict(operation=full["operation"],reservation=reservation,session=full["session"],request=request)
    slots={field:field+"-fixture" for field in ("Orion","M20")}
    fixture.BASE=scope
    fixture.SLOTS=slots
    args,_=fixture.make("noApprovedCause")
    stop=Event()
    proofs={}
    endpoint=None
    worker=None
    calls=[]
    initial=mutated if case=="bad-baseline" else factory

    class WitnessOwner(OriginalChildCustody):
        def launch(self,args,**kwargs):
            assert calls==["issue","consume"] and endpoint is not None
            assert json.dumps(endpoint).encode() in (directory/"decam-startup.js").read_bytes()
            return super().launch([sys.executable,"-I","-S","-B","-u","-c",GUI,
                                   str(qt["RUNTIME"]),endpoint,str(directory),child_code.replace("app=QCoreApplication([])\n","")],stdin=subprocess.PIPE,**kwargs)
    owner=WitnessOwner()
    starter=launch["DecamNativeStart"](owner,check_image=lambda path,pin:path.is_file() and pin==launch["PI_HASH"],
                                     open_locks=open_locks,scan_pixinsight=lambda:False)

    @contextmanager
    def observe_parent(**bound):
        assert bound==dict(scope=full,ack=ack,grant=grant,guardian_pid=guardian_pid)
        with original_parent["_original_parent"](registry,scope=full,ack=ack,grant=grant,
                                                  guardian_pid=guardian_pid) as live:
            yield live

    def open_pipe(address):
        nonlocal endpoint
        endpoint=address
        return LocalPipe(address)

    def issue(seen,report):
        assert seen==full and endpoint is not None
        assert (directory/"decam-startup.js").is_file() and (directory/"decam-start-prepared.json").is_file()
        assert owner.child is None
        try:
            with (directory/"decam-startup.js").open("r+b"): pass
        except OSError as exc:
            assert exc.winerror==32 or exc.errno==13
        else:
            raise AssertionError("Startup not protected while authorization is requested")
        observer=candidato/"osserva-prova.cjs"
        params=[shutil.which("node.exe"),str(observer),str(root),encode(full).decode(),
                report["bindingSha256"],str(registry),grant["activeSha256"],grant["originalSha256"]]
        readback=subprocess.run(params,capture_output=True,check=True)
        assert json.loads(readback.stdout)["entrySha256"]==report["startupSha256"]
        params[4]="0"*64
        altered=subprocess.run(params,capture_output=True,check=False)
        assert altered.returncode!=0 and b"DECAM_PREPARED_ENTRY_BINDING" in altered.stderr
        calls.append("issue")
        return signed.channel.issue_start(seen,report)

    def consume(actual,expected):
        calls.append("consume")
        return signed.channel.consume_start(actual,expected)

    def verify_product(slot,data):
        proof=proofs[slot["field"]]
        assert sha256(data).hexdigest()==proof["xisfSha256"]
        return proof

    def make_parent(connection,original_peer,**kwargs):
        nonlocal worker
        assert kwargs["scope"]==scope and kwargs["invocations"]==slots
        descriptor=kwargs["descriptor_sha256"]
        base=dict(scope,nonce=kwargs["nonce"],descriptorSha256=descriptor)
        proc=owner.child
        for name,value in {"filters-before.xspd":initial,"filters-after.xspd":after}.items():
            (directory/name).write_bytes(value)
        common=dict(base,slot=221)
        frames=[
            dict(common,schema="BKL046_DECAM_PROFILE_BEFORE_V1",before=ref(initial),fragment=ref(fragment),
                 configuredGaiaSha256=gaia_digest),
            dict(common,schema="BKL046_DECAM_PROFILE_AFTER_V1",after=ref(after),baselineCatalogSha256=hash_of(initial)),
            dict(common,schema="BKL046_DECAM_PROFILE_CONFIRM_V1",settingsSha256=settings_digest,
                 configuredGaiaSha256=gaia_digest,baselineCatalogSha256=hash_of(initial),
                 readbackCatalogSha256="0"*64 if case=="bad-confirmation" else hash_of(after)),
        ]
        qt["transmit"](proc,encode([encode(row).hex() for row in frames]))
        worker=pool.submit(produce,case,directory,slots,stop,args,initial,proofs,base,descriptor,proc)
        return AdmittedDecamParent(connection,original_peer,**kwargs)

    signed=SignedBroker(root=root,registry=registry,scope=full,grant=grant,mode=case)
    close_original=partial(close_fixture,signed=signed,registry=registry,grant=grant,ack=ack,full=full,owner=owner,
                  transmit=qt["transmit"],closer=closer,window_tool=window_tool,case=case,calls=calls,
                  open_locks=open_locks,check_settings=lambda:sha256((profile/"settings-candidata.json").read_bytes()).hexdigest()==settings_digest)
    attempt=DecamAttempt(owner=owner,starter=starter,open_pipe=open_pipe,open_original=qt["identity"],
             make_peer=peer["OriginalPeer"],make_parent=make_parent,observe_parent=observe_parent,assemble=bind["assemble"])
    with ThreadPoolExecutor(max_workers=1) as pool:
        try:
            try:
                result,closure=attempt.run(scope=full,ack=ack,grant=grant,guardian_pid=guardian_pid,
                        storage_root=root.as_posix(),request=request,invocations=slots,plan_raw=plan,
                        settings_raw=settings,fragment=fragment,render=render["render_script"],
                        read=lambda path:(Path("O:/")/path).read_bytes(),issue_start=issue,consume_start=consume,
                        check_custody=lambda:True,check_capacity=lambda path:path.exists(),
                        parent_inputs=dict(fragment_sha256=hash_of(fragment),factory=factory,csv=csv,curve=curve,
                                           verify_product=verify_product,safe_path=safe_path,api=api),
                        close_original=close_original,profile_seconds=8,stage_seconds=5)
            except ValueError as exc:
                result=str(exc)
                closure=None
            finally:
                stop.set()
                if worker: worker.result(timeout=6)
            requests=[field for n,field in enumerate(slots,1) if (directory/f"stage-{n}-request.json").exists()]
            expected={"valid":("NEGATIVE_CAUSE_UNPROVEN",["Orion","M20"]),
                      "bad-baseline":("DECAM_PROFILE_BASELINE_CHANGED",[]),
                      "bad-confirmation":("DECAM_PROFILE_PIPE_MESSAGE",[]), "expired-close":("DECAM_CHANNEL_CLOSE_EXPIRED",["Orion","M20"])}
            assert (result,requests)==expected[case],(case,result,requests)
            if case=="valid":
                assert closure["windowGone"] and owner.child.poll()==0
                assert calls==["issue","consume","close-issued","close-consumed"]
                assert (directory/"native-stdout.log").read_bytes().splitlines()==[b"ORION_ACCEPTANCE_READ"]
                proof={key:closure["close"][key] for key in ("reservation","terminalSha256","frameSha256","pid","creationFiletime")}
                proof.update(exitCode=0,windowGone=True,originalHandleVerified=True)
                assert signed.channel.finish(proof) is True
                code=0
            elif case=="expired-close":
                assert calls==["issue","consume","close-issued"] and owner.child.poll() is None
                assert not (directory/"window-close-intent.json").exists()
        finally:
            signer=signed.report()
            signed.close()
            if owner.child:
                qt["stop"](owner.child)
                owner.child.stdin.close()
                if closure is None:
                    code=attempt.release_artifacts_after_exit()
        return dict(case=case,outcome=result,requests=requests,originalExitCode=code,
                    windowClosedOrdinarily=closure is not None,signedPermits=signer["permitsIssued"],
                    observedExitBySeparateHandle=(signer["recorded"]==1))



from tempfile import TemporaryDirectory
original_parent=pinned("BKL046-MARS-DECam-Gaia-parent-R4-v1/original_parent.py",
    "762988040211010a3a6f9794a0123d734fe67d2d4d8207da28720b90566bc7bf","original_parent")
guardian_code=pinned("BKL046-MARS-DECam-Gaia-parent-R4-v1/guardian.py",
    "7e30b71581360e5f8be26db89d039ceda0d415e0f63d02810aa8f96b7dd9a263","guardian")
anchor=Path(guardian_code["__file__"]).parent

def run_fixture(case):
    canonical=qt["STATE"]
    before=canonical.read_bytes()
    with TemporaryDirectory(prefix="tmp-decam-supervisor-",dir=anchor) as temporary:
        work=Path(temporary)
        registry=work/"r4-fixture-state"
        with guardian_code["isolated_guardian"](work) as guardian:
            with subprocess.Popen([sys.executable,"-I","-S","-B",str(Path(__file__)),*sys.argv[1:],
                                   "--isolated-parent",case,str(work)],
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as parent:
                with qt["identity"](parent.pid) as query:
                    facts=query.observe()
                exact=dict(pid=parent.pid,creationFiletime=facts["creationFiletime"])
                grant=guardian.bind(exact)
                grant.update(milestone="BKL-046",guardianPid=guardian.process.pid,
                             r4ManifestSha256=bind["R4_MANIFEST"],activeSha256=grant["acquiredSha256"])
                scope=dict(operation=grant["operation"],session=facts["session"],reservation=grant["reservation"],
                           originalParentPid=parent.pid,originalParentFiletime=facts["creationFiletime"])
                ack=dict(exact,status="ORIGINAL_BOUND",callerPid=os.getpid())
                envelope=dict(scope=scope,ack=ack,grant=grant,state=str(registry),guardianPid=guardian.process.pid)
                output,errors=parent.communicate(encode(envelope)+b"\n",timeout=60)
                assert parent.returncode==0,(case,errors.decode(errors="replace"),output.decode(errors="replace"))
                result=json.loads(output.splitlines()[-1])
            guardian.guard()
            if case=="valid":
                assert result["originalExitCode"]==0 and result["requests"]==["Orion","M20"]
                result["isolatedReleaseSha256"]=guardian.release(parent.returncode,work)
                assert not (registry/"active.json").exists()
            else:
                result["isolatedReleaseSha256"]=None
        if case!="valid":
            assert (registry/"active.json").read_bytes()==guardian.acquired
            assert not (registry/f"{guardian.reservation}-released.json").exists()
            result["isolatedReservationRetained"]=True
        assert canonical.read_bytes()==before
        return result

if parent_invocation:
    assert parent_invocation[0]=="--isolated-parent" and len(parent_invocation)==3
    work=Path(parent_invocation[2])
    lease=json.loads(sys.stdin.buffer.readline())
    assert work.parent==anchor and work.name.startswith("tmp-decam-supervisor-")
    assert Path(lease["state"])==work/"r4-fixture-state"
    print(json.dumps(run(parent_invocation[1],work,lease),sort_keys=True))
else:
    before=qt["STATE"].read_bytes()
    cases=[run_fixture(case) for case in ("valid","bad-baseline","expired-close")]
    print(json.dumps(dict(cases=cases,activeSha256=sha256(before).hexdigest(),
                    installedR4Isolated=True,originalR4ParentAttested=True,actualScientificSupervisor=True,
                    scientificProductsSimulated=True,realOrdinaryWindowClose=True,startupReadByNodeBeforeIssuance=True,closeEvidenceReadByNodeBeforeIssuance=True,nativePixInsight=False,integratedDpapiPermits=True,canonicalAdmissionRequested=False),sort_keys=True))