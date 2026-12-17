"""Run the MARS supervisor on a real named pipe with laboratory MGC results."""
from contextlib import nullcontext
from time import monotonic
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
R=O/"BKL046-MARS-ZTF-V9-Conferma-R4-Integrata-20261207/replica"
PREVIOUS=O/"BKL046-MARS-ZTF-V9-Hook-MARS-20261207"
NODE=sys.argv[1]
sys.path.insert(0,str(HERE))
from mars_supervisore import MarsSupervisor
from m20_evidence import M20AfterSnapshot,M20TerminalEvidence
from custodia_ztf import HeldArtifacts
from terminale import TerminalExchange,wire

fixture=PREVIOUS/"collauda.py"
assert sha256(fixture.read_bytes()).hexdigest()=="fa4b8f38f16dd2c6a3b64a0a660e697c7420e7892ec97633629175cb2c0e2c6b"
cells=runpy.run_path(str(fixture))
atlas,safe,api,identity=(cells[key] for key in ("atlas","safe","api","identity"))
stage=runpy.run_path(str(HERE/"mars_custodia.py"))
scientific=cells["fixture"]


def load(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    code={"__name__":"mars_pipe_fixture","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),code)
    return code

terminal=O/"BKL046-MARS-ZTF-riscontro-terminale-M20-20261204/verifica.py"
prior_args=sys.argv
try:
    sys.argv=[prior_args[0],str(O),str(O),str(O),str(HERE)]
    evaluator=load(terminal,"09cd6504a8cf95da87d07015c5ce1e82cf1aebe8f06d9d22068752cc356b265c")
finally:
    sys.argv=prior_args


r4=load(R/"fonte_r4.py","51b1742f1382f90c47a7674d79b35ea1391c90c955ff0d91223e3cb126871f08")
kernel=r4["kernel"]
peer=kernel.GetNamedPipeClientProcessId
peer.argtypes=(w.HANDLE,ct.POINTER(w.ULONG))
peer.restype=w.BOOL
LocalPipe=load(O/"BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
    "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d")["LocalPipe"]


def observe(process):
    times=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    if not kernel.GetProcessTimes(int(process._handle),*(ct.byref(it) for it in times)) or not kernel.ProcessIdToSessionId(process.pid,ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    creation=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime
    return r4["ProcessWitness"](process.pid,creation,session.value)


def attempt(mode,base,field,atlas_handle,atlas_info,atlas_identity):
    atlas_pin=stage["ATLAS_SHA256"]
    root=base/str(uuid4())
    root.mkdir()
    prefix=f"stage-{1 if field=='Orion' else 2}-"
    session=w.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ct.byref(session))
    scope=dict(operation=scientific["FAMILY"],reservation=root.name,session=session.value,request="testimone-mars")
    invocations=dict(Orion="orion-fixture",M20="m20-fixture")
    slot={**scope,"field":field,"invocation":invocations[field]}
    pinned={}
    original=None
    unrelated=None
    connection=None
    polls=0
    def admitted():
        nonlocal polls
        if original is None:
            return True
        polls+=1
        original.check()
        pid=w.ULONG()
        return bool(peer(connection.fileno(),ct.byref(pid))) and pid.value==original.pid and (
            mode!="lostLease" or polls<10)
    def register(candidate,role,file_id):
        assert candidate==slot
        pinned[role]=file_id

    owner=HeldArtifacts(root,scope=scope,invocations=invocations,safe_path=safe,api=api,
        assert_live=lambda candidate:candidate==slot and admitted(),
        attested_identity=lambda _,role,*__:pinned[role])
    baseline=root/(prefix+"calibrated.xisf")
    baseline.write_bytes(cells["baseline_raw"])
    register(slot,"calibratedImage",identity(baseline))
    base_pin=cells["pin"](cells["baseline_raw"])
    def verify_baseline(candidate,raw):
        claim=dict(schema="BKL046_ZTF_SPFC_BASELINE_RECEIPT_V1",scope=candidate,
            fitsSha256=scientific["source_sha"],xisfSha256=sha256(raw).hexdigest(),properties=scientific["terms"])
        assert scientific["stage"].verified_stage(raw,claim,slot,source_sha256=scientific["source_sha"],
            attest_original=lambda value:value is claim)==7
        return dict(field=field,xisfSha256=claim["xisfSha256"])
    owner.verify_before_mgc(slot,base_pin["byteLength"],base_pin["sha256"],verify_baseline)
    retained=owner.stage_pin(slot,"calibratedImage")
    capture=M20AfterSnapshot(root=root,slot=slot,owner=owner,safe_path=safe,identify=identity,
        register=register,assert_live=lambda candidate:candidate==slot and admitted()) if field=="M20" else None
    if mode=="afterCollision":
        (root/(prefix+"after.xisf")).write_bytes(b"preexisting")
    mars=stage["MarsModelStage"](root=root,slot=slot,atlas=atlas,scope=slot,owner=owner,safe_path=safe,
        identify=identity,register=register,live=lambda cell:cell==slot and admitted(),
        verified_spectra=lambda cell:cell==slot,
        atlas_custody=lambda path,expected:path==atlas.as_posix() and expected==atlas_pin and
            api.info(atlas_handle)==atlas_info and identity(atlas)==atlas_identity,
        continuation=lambda cell:cell==slot and mode!="m20NoConsent",read_model=cells["read_model"],
        capture_after=capture.capture if capture else None)
    nonce=uuid4().hex
    supervision=MarsSupervisor(scope=slot,nonce=nonce,used_endpoints=(),stage=mars,live_seconds=20)
    model=root/"fixture-model.xisf"
    model.write_bytes(cells["model_raw"])
    stage_terminal=field=="M20" and mode in {"ordinary","terminalFlag","terminalOrdinal","terminalPin"}
    route=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    signed_plan="7"*64
    start=dict(**slot,nonce=nonce,descriptorSha256="8"*64,schema="BKL046_ZTF_M20_CONTINUATION_START_V1",
               sequence=2,grantSha256="9"*64,orionProofSha256="a"*64,treatmentSha256="b"*64)
    raw_start=wire(start)
    start_sha=sha256(raw_start).hexdigest()
    request=json.dumps(dict(mode=mode,scope=slot,nonce=nonce,pin=supervision.launch_pin(),
        baseline=retained,model=str(model),statistics=cells["expect_stats"],
        terminal=route if stage_terminal else None,startSha256=start_sha,descriptorSha256=start["descriptorSha256"]))

    expected={"badOrder":"ZTF_MARS_SUPERVISOR_ORDER","changedChunk":"ZTF_MARS_SUPERVISOR_PIN",
        "foreignPeer":"ZTF_MARS_SUPERVISOR_AUTHORITY","lostLease":"ZTF_MARS_SUPERVISOR_AUTHORITY",
        "wrongAtlas":"ZTF_MARS_SUPERVISOR_ATLAS","foreignBaseline":"ZTF_MARS_STAGE_BASELINE",
        "badOrdinal":"ZTF_MARS_SUPERVISOR_ORDINAL","m20NoConsent":"ZTF_MARS_STAGE_M20_CONTINUATION",
        "unexpectedModel":"ZTF_MARS_STAGE_UNEXPECTED_MODEL","afterCollision":"ZTF_M20_AFTER_EXISTS"}
    expected.update({"consoleHuge":"ZTF_MARS_SUPERVISOR_CONSOLE_BEGIN",
        "consoleDigest":"ZTF_MARS_SUPERVISOR_CONSOLE_PROOF","consoleOffset":"ZTF_MARS_SUPERVISOR_CONSOLE_CHUNK",
        "consoleBase64":"ZTF_MARS_SUPERVISOR_CONSOLE_CHUNK","consoleCollision":"ZTF_MARS_STAGE_CONSOLE_EXISTS",
        "consoleReplay":"ZTF_MARS_SUPERVISOR_CONSOLE_BEGIN","consoleClaimChanged":"ZTF_MARS_STAGE_CONSOLE_PIN"})
    result=None
    reason=None
    verdict=transcript=terminal_error=None
    with LocalPipe(supervision.endpoint) as listener, (LocalPipe(route) if stage_terminal else nullcontext()) as relay:
        listener.begin_accept()
        if relay:
            relay.begin_accept()
        actual=subprocess.Popen([NODE,str(HERE/"testimone.cjs")],stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        if mode=="foreignPeer":
            unrelated=subprocess.Popen([NODE,"-e","setTimeout(()=>{},10000)"])
        original=observe(actual if unrelated is None else unrelated)
        try:
            actual.stdin.write(request)
            actual.stdin.close()
            actual.stdin=None
            connection=listener.accept(5)
            try:
                result=supervision.serve(connection,assert_peer_and_admission=lambda candidate:
                    candidate==slot and admitted())
            except ValueError as exc:
                reason=str(exc)
                assert reason==expected[mode],(mode,reason)
            except OSError:
                if mode!="fakeReceipt":
                    raise
            if result is not None:
                for artifact in (["console.txt","model.xisf"] if field=="Orion" else ["console.txt"]):
                    try:
                        with (root/(prefix+artifact)).open("r+b"):
                            pass
                    except PermissionError:
                        pass
                    else:
                        raise AssertionError("MARS output lost custody")
            if stage_terminal and result is not None:
                connection=relay.accept(5)
                bound={**slot,"pid":original.pid,"processCreationFiletime":original.creation,
                    "atlasSha256":atlas_pin,"channel":"R","stage":"POST_SPFC_BEFORE_MGC",
                    "continuationStartSha256":start_sha}
                evidence=M20TerminalEvidence(expected=bound,result=result,owner=owner,
                    assert_live=lambda candidate:candidate==bound and admitted(),identity_for=lambda _,role:pinned[role])
                guard_speaker=admitted
                class Publication:
                    accepted=True
                    binding=start
                    def __init__(self, pipe):
                        self.connection=pipe
                    def _peer(self):
                        assert guard_speaker()
                    def _time(self):
                        assert monotonic()<deadline
                    def _read(self):
                        self._time()
                        self._peer()
                        assert self.connection.poll(3)
                        return self.connection.recv_bytes(2048)

                def review(active,window,console):
                    evidence.verify_window(active,window)
                    assert sha256(console).hexdigest()==result["console"]["sha256"]
                    return None

                deadline=monotonic()+10
                exchange=TerminalExchange(Publication(connection),expected=bound,start_frame=raw_start,
                    live=lambda candidate:candidate==bound and admitted(),acquire=evidence.acquire,
                    review_console=review,verify_diagnostic=lambda *_:False,
                    verify_terminal=lambda active,receipt,held,verifier:evidence.verify(
                        active,receipt,held,verifier,evaluator["verify_terminal"]),
                    baseline_pin=retained,signed_binding_sha256=signed_plan)
                try:
                    verdict=exchange.run()
                    assert verdict=="INCONCLUSIVE_MISSING_DIAGNOSTIC" and exchange.transcript
                    transcript=sha256(exchange.transcript).hexdigest()
                except ValueError as exc:
                    terminal_error=str(exc)
                finally:
                    relay.close()

        finally:
            listener.close()
            raw,error=actual.communicate(timeout=10)
            original.close()
            if unrelated is not None:
                unrelated.terminate()
                unrelated.wait(timeout=5)
            owner.release_original(lambda settled:settled==scope and actual.returncode==0)
    assert not error and actual.returncode==0,(mode,error,actual.returncode)
    got=json.loads(raw)
    if mode=="ordinary" or stage_terminal:
        assert got["result"]==result and result["validModel"] is (field=="Orion")
        assert result["nativeReason"] is None and not result["reasonIndependentlyVerified"]
    else:
        assert got["result"] is None and got["error"],got
        if mode=="fakeReceipt":
            assert got["error"]=="ZTF_MARS_TRANSPORT_REPLY"
    if stage_terminal:
        expected_terminal={"ordinary":None,"terminalFlag":"ZTF_M20_EVIDENCE_DECLARATION",
            "terminalOrdinal":"ZTF_M20_EVIDENCE_ORDINAL","terminalPin":"ZTF_M20_EVIDENCE_PIN"}[mode]
        assert terminal_error==expected_terminal,(mode,terminal_error,got)
        assert got["verdict"]==verdict
        if mode=="ordinary":
            assert verdict=="INCONCLUSIVE_MISSING_DIAGNOSTIC" and transcript is not None
        else:
            assert verdict is None and transcript is None and got["terminalError"],got
    if mode=="afterCollision":
        assert (root/(prefix+"after.xisf")).read_bytes()==b"preexisting"
    console_path=root/(prefix+"console.txt")
    if mode in {"consoleHuge","consoleDigest","consoleOffset","consoleBase64"}:
        assert not console_path.exists()
    if mode=="consoleCollision":
        assert console_path.read_bytes()==b"preexisting"
    if result is not None:
        raw_console=console_path.read_bytes()
        piece="MGC fixture diagnostic. Risultato da verificare: àλ.\r\n".encode("utf-8")
        expected_bytes=1024**2 if field=="Orion" else len(piece)
        expected_console=(piece*((expected_bytes+len(piece)-1)//len(piece)))[:expected_bytes]
        assert raw_console==expected_console and result["console"]["sha256"]==sha256(expected_console).hexdigest()
    return dict(case=mode,field=field,serverRefused=reason,clientAccepted=got["result"] is not None,
                consoleBytes=result["console"]["byteLength"] if result else 0,frames=got["frames"],
                retainedModel=result["validModel"] if result else False,
                terminalOutcome=verdict,terminalRefused=terminal_error,transcriptSha256=transcript,
                afterSnapshotBytes=result.get("after",{}).get("byteLength",0) if result else 0,
                coverageEstablished=False)


if __name__=="__main__":
    assert safe(atlas)==atlas
    handle=api.open(atlas)
    try:
        info=api.info(handle)
        atlas_identity=identity(atlas)
        size=(info[3]<<32)|info[4]
        sha=api.digest(handle,size,lambda:None)
        assert sha==stage["ATLAS_SHA256"] and api.info(handle)==info and identity(atlas)==atlas_identity
        with tempfile.TemporaryDirectory(prefix="mars-pipe-",dir=HERE) as name:
            modes=("ordinary","badOrder","changedChunk","foreignPeer","lostLease",
                   "wrongAtlas","foreignBaseline","badOrdinal","fakeReceipt","consoleHuge","consoleDigest",
                   "consoleOffset","consoleBase64","consoleCollision","consoleReplay","consoleClaimChanged")
            results=[attempt(mode,Path(name),"Orion",handle,info,atlas_identity) for mode in modes]
            results.extend(attempt(mode,Path(name),"M20",handle,info,atlas_identity)
                for mode in ("ordinary","m20NoConsent","unexpectedModel","afterCollision","terminalFlag","terminalOrdinal","terminalPin"))
    finally:
        api.close(handle)
    print(json.dumps(dict(cases=results,realWindowsPipe=True,realFileCustody=True,atlasSha256=sha,
        mgcRuntimeSimulated=True,nativeAdmission=False,pixInsightStarted=False,scientificClosures=0),indent=2))
