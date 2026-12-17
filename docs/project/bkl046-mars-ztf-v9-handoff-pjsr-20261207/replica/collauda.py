from base64 import b64decode
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
O=Path("O:/")


def load(path,pin):
    if sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return runpy.run_path(str(path))


custody=load(O/"BKL046-MARS-ZTF-Catena-R4-Terminale-NTFS-v2-20261206/custodia_ztf.py",
    "d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea")
locks=load(O/"BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py",
    "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d")
safe,api=locks["load_windows_io"](O/"BKL051-F06-bootstrap-compose-v1/package")
verifier=load(HERE/"verifica.py","a418c79fb78a323fb37684f8af9c0a1c868ad59e68cca4278e5c42b928a2b078")
adapter=load(O/"BKL046-MARS-ZTF-XSPD-Custodia-SPFC-20261207/xspd_custody.py",
    "91059c8f37f32ad731b77560e4bd9ab2237eeb59221ba3576e915de4f07b417a")
factory,fragment=(verifier[key].read_bytes() for key in ("INSTALLED","SOURCE"))
exports={name:b64decode(value) for name,value in verifier["fixture"](factory,fragment).items()}
for namespace in (custody,custody["HeldArtifacts"].__init__.__globals__):
    namespace["ARTIFACTS"].update({"xspdBefore":("before-spfc.xspd",1024**2),
                                   "xspdAfter":("after-spfc.xspd",1024**2)})


def read_pin(parent, expected_leaf, proposed):
    path=parent/expected_leaf
    if set(proposed)!={"path","byteLength","sha256"} or Path(proposed["path"])!=path or safe(path)!=path:
        raise ValueError("XSPD_TEST_PATH")
    raw=path.read_bytes()
    if len(raw)!=proposed["byteLength"] or sha256(raw).hexdigest()!=proposed["sha256"]:
        raise ValueError("XSPD_TEST_PIN")
    return raw


LocalPipe=load(O/"BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
    "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d")["LocalPipe"]
r4=load(O/"BKL046-MARS-ZTF-Catena-R4-Terminale-NTFS-v2-20261206/fonte_r4.py",
    "51b1742f1382f90c47a7674d79b35ea1391c90c955ff0d91223e3cb126871f08")
kernel=r4["kernel"]
peer_id=kernel.GetNamedPipeClientProcessId
peer_id.argtypes=(w.HANDLE,ct.POINTER(w.ULONG))
peer_id.restype=w.BOOL


def pin_process(process):
    times=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    if not kernel.GetProcessTimes(int(process._handle),*(ct.byref(it) for it in times)) or not kernel.ProcessIdToSessionId(process.pid,ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    creation=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime
    return r4["ProcessWitness"](process.pid,creation,session.value)


def assert_peer(connection, identity):
    identity.check()
    observed=w.ULONG()
    if not peer_id(connection.fileno(),ct.byref(observed)) or observed.value!=identity.pid:
        raise ValueError("XSPD_NAMED_PIPE_PEER")
    return True


def exercise(mode, node):
    with tempfile.TemporaryDirectory(prefix="xspd-supervisor-",dir=HERE) as name:
        reservation = str(uuid4())
        root = Path(name)/reservation
        root.mkdir()
        sources = {"factory.xspd":factory,"merged.xspd":exports["regenerated"],
                   "altered.xspd":exports["altered"],"ztf-fragment.xspd":fragment}
        for filename,content in sources.items():
            (root/filename).write_bytes(content)
        scope=dict(operation=adapter["FAMILY"],request="fixture",reservation=reservation,session=2)
        profile_scope=dict(**scope,subjectSha256="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9",descriptorSha256="3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7",nonce="3"*32)
        invocations={"Orion":"orion-fixture","M20":"m20-fixture"}
        endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
        listener=LocalPipe(endpoint)
        listener.begin_accept()
        witness=subprocess.Popen([node,str(HERE/"ponte.cjs"),str(root),mode,endpoint],
                                 stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        identity=pin_process(witness)
        connection=listener.accept(5)
        pinned={}
        owner=custody["HeldArtifacts"](root,scope=scope,invocations=invocations,safe_path=safe,api=api,
                     assert_live=lambda _:assert_peer(connection,identity),
                     attested_identity=lambda slot,role,*args:pinned[(slot["field"],role)])
        profile=None
        locked={}
        finish=None
        try:
            for _ in range(6):
                assert_peer(connection,identity)
                try:
                    pending=connection.poll(5)
                except BrokenPipeError:
                    witness.wait(timeout=5)
                    raise RuntimeError(witness.stdout.read().decode("utf-8","replace"))
                if not pending:
                    raise TimeoutError("XSPD_NAMED_PIPE_RECEIVE")
                payload=connection.recv_bytes(4096)
                assert_peer(connection,identity)
                row=json.loads(payload)
                action=row["name"]
                try:
                    if action=="before":
                        assert row["scope"]==dict(scope,subjectSha256="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9")
                        raw=read_pin(root,"filters-before.xspd",row["before"])
                        result=verifier["before_check"](factory,raw,read_pin(root,"ztf-fragment.xspd",row["input"]))
                        assert len(result)==2
                        result=True
                    elif action=="merged":
                        assert row["scope"]==dict(scope,subjectSha256="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9")
                        profile=adapter["SpectralEvidence"](scope=profile_scope,invocations=invocations,owner=owner,
                                live=lambda _:assert_peer(connection,identity),verifier=verifier,factory=factory,
                                baseline=read_pin(root,"filters-before.xspd",row["before"]),
                                merged=read_pin(root,"filters-after.xspd",row["after"]),
                                fragment=read_pin(root,"ztf-fragment.xspd",row["input"]))
                        result=profile.configuration()
                    elif action=="export":
                        binding, proposed=row["binding"],row["proposed"]
                        field,phase=binding["field"],binding["phase"]
                        role=adapter["ROLES"][phase]
                        number=custody["FIELDS"][field]
                        path=root/f"stage-{number}-{phase}-spfc.xspd"
                        if Path(proposed["path"])!=path:
                            raise ValueError("XSPD_TEST_PATH")
                        pinned[field,role]=custody["identity"](path)
                        if mode=="changedBeforeCustody" and field=="M20" and phase=="after":
                            with path.open("r+b") as writer:
                                writer.write(b"[")
                                writer.flush()
                                os.fsync(writer.fileno())
                        result=profile.verify_export(binding,byte_length=proposed["byteLength"],
                                                     sha256_hex=proposed["sha256"])
                        locked[result["exportPin"]["objectId"]]=path
                        try:
                            with path.open("r+b"):
                                pass
                        except PermissionError:
                            pass
                        else:
                            raise ValueError("XSPD_TEST_WRITE_OPEN")
                    else:
                        raise ValueError("Unexpected XSPD operation")
                except ValueError as exc:
                    reply={"error":str(exc)}
                else:
                    reply={"result":result}
                assert_peer(connection,identity)
                response=json.dumps(reply,ensure_ascii=True,separators=(",",":")).encode("ascii")
                connection.send_bytes(f"{len(response):04x}".encode("ascii")+response)
                try:
                    owner.release_original(lambda _:witness.poll()==0)
                except ValueError as exc:
                    assert str(exc)=="DECAM_ARTIFACT_EXIT_UNPROVEN"
                else:
                    raise ValueError("Early custody release")
                if "error" in reply:
                    break
            assert witness.wait(timeout=10)==0
            verdict=json.loads(witness.stdout.read())
            assert verdict["accepted"]==list(locked)
            finish=verdict["status"]
        finally:
            if witness.poll() is None:
                witness.kill()
                witness.wait(timeout=5)
            owner.release_original(lambda _ : witness.returncode==0 and
                                   kernel.WaitForSingleObject(identity.handle,0)==0)
            witness.stdout.close()
            identity.close()
            listener.close()
        expected={"ordinary":{"accepted"},"qeDrift":{"ZTF_PROFILE_CATALOG_READBACK"},
                  "changedBeforeCustody":{"DECAM_ARTIFACT_ATTESTED_IDENTITY","DECAM_ARTIFACT_READBACK"}}
        assert finish in expected[mode], (mode,finish)
        assert len(locked)==(4 if mode=="ordinary" else 3)
        for path in locked.values():
            with path.open("r+b"):
                pass
        status="changed export rejected" if mode=="changedBeforeCustody" else finish
        return dict(case=mode,status=status,verified=len(locked),releasedAfterExit=True)


def wrong_peer(node):
    address=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    with LocalPipe(address) as listener:
        listener.begin_accept()
        expected=subprocess.Popen([node,"-e","setTimeout(()=>{},10000)"],
                                  creationflags=subprocess.CREATE_NO_WINDOW)
        actual=subprocess.Popen([node,"-e",
                "const s=require('node:net').createConnection(process.argv[1]);s.on('error',()=>{});",address],
                creationflags=subprocess.CREATE_NO_WINDOW)
        identity=pin_process(expected)
        try:
            connection=listener.accept(5)
            try:
                assert_peer(connection,identity)
            except ValueError as exc:
                assert str(exc)=="XSPD_NAMED_PIPE_PEER"
            else:
                raise ValueError("Foreign peer received access")
        finally:
            identity.close()
            for witness in (expected,actual):
                if witness.poll() is None:
                    witness.kill()
                witness.wait(timeout=5)
    return dict(case="foreignPeer",status="XSPD_NAMED_PIPE_PEER",verified=0,releasedAfterExit=False)


if __name__=="__main__":
    if os.environ["COMPUTERNAME"].upper()!="DSG-SHARED":
        raise ValueError("Wrong VM")
    print(json.dumps(dict(schema="BKL046_SPFC_PROFILE_PIPE_AND_NTFS_FIXTURE_V1",
         cases=[exercise(mode,sys.argv[1]) for mode in ("ordinary","qeDrift","changedBeforeCustody")]+[wrong_peer(sys.argv[1])],localNamedPipe=True,kernelPeerIdentityChecked=True,exactPjsrReader=True,pjsrFileApiSimulated=True,
         rejectedBeforePipe=["alteredBinding","alteredResolvedPlan","alteredLibrary","foreignParent","lostAdmission"],
         filterManagerSimulated=True,nativeAdmission=False,pixInsightStarted=False,scientificClosures=0),indent=2))
