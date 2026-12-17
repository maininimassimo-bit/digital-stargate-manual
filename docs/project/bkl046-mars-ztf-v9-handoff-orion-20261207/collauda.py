"""Exercise the Orion open/save/reopen adapter and parent custody across a real Windows pipe."""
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
PREVIOUS=O/"BKL046-MARS-ZTF-V9-Trattamento-Orion-20261207/collauda.py"
assert sha256(PREVIOUS.read_bytes()).hexdigest()=="d854870e077c5d5a687eab79c01c2ecb4bf330dc08902e0ff8225885b3990996"
data=runpy.run_path(str(PREVIOUS))
api,safe=data["api"],data["safe"]
sys.path.insert(0,str(HERE))
from orion_supervisore import OrionSupervisor
from trattamento_orion import OrionTreatment,FAMILY,FITS_PIN
from custodia_ztf import HeldArtifacts,identity
NODE=sys.argv[1]


def load(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    code={"__name__":"orion_pipe_fixture","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),code)
    return code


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


def attempt(mode,base,template):
    root=base/str(uuid4())
    root.mkdir()
    session=w.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ct.byref(session))
    scope=dict(operation=FAMILY,reservation=root.name,session=session.value,request="testimone-orion")
    slot={**scope,"field":"Orion","invocation":"orion-fixture"}
    pinned={}
    original=None
    unrelated=None
    connection=None
    def admitted():
        if original is None:
            return True
        original.check()
        pid=w.ULONG()
        return bool(peer(connection.fileno(),ct.byref(pid))) and pid.value==original.pid
    def register(candidate,role,file_id):
        assert candidate==slot
        pinned[role]=file_id

    owner=HeldArtifacts(root,scope=scope,invocations={"Orion":"orion-fixture","M20":"m20-fixture"},
        safe_path=safe,api=api,assert_live=lambda candidate:candidate==slot and admitted(),
        attested_identity=lambda _,role,*__:pinned[role])
    baseline=root/"stage-1-calibrated.xisf"
    pattern=root/"stage-1-model.xisf"
    for role,leaf,raw in (("calibratedImage",baseline,data["baseline"]),("model",pattern,data["model"])):
        leaf.write_bytes(raw)
        register(slot,role,identity(leaf))
        pin=data["pin"](raw)
        owner.read(slot,role,pin["byteLength"],pin["sha256"])
    first=owner.stage_pin(slot,"calibratedImage")
    gradient=owner.stage_pin(slot,"model")
    issuer=OrionTreatment(root=root,slot=slot,owner=owner,safe_path=safe,identify=identity,
        register=register,assert_live=lambda candidate:candidate==slot and admitted(),
        read_source=lambda candidate,pin:data["source"],
        verify_product=lambda candidate,**args:data["reader"]["verify_orion_product"](candidate,parse=data["parse"],**args),
        allowed_wcs_arcsec=1e-6)
    if mode=="collision":
        issuer.output.write_bytes(b"existing")
    nonce=uuid4().hex
    service=OrionSupervisor(scope=slot,nonce=nonce,used_endpoints=(),treatment=issuer,live_seconds=120)
    request=json.dumps(dict(mode=mode,scope=slot,nonce=nonce,pin=service.launch_pin(),template=str(template),
        baseline=first,model=gradient,paths=dict(root=root.as_posix(),baseline=baseline.as_posix(),
        model=pattern.as_posix(),output=issuer.output.as_posix(),coveredPixels=int(data["mask"].sum()))))
    outcomes={"collision":"ZTF_ORION_TREATMENT_OUTPUT","savedDiffers":"ZTF_XISF_TREATMENT_PIXELS",
              "foreignPeer":"ZTF_ORION_SUPERVISOR_AUTHORITY"}
    result=None
    reason=None
    with LocalPipe(service.endpoint) as listener:
        listener.begin_accept()
        actual=subprocess.Popen([NODE,str(HERE/"testimone.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,text=True)
        if mode=="foreignPeer":
            unrelated=subprocess.Popen([NODE,"-e","setTimeout(()=>{},30000)"])
        original=observe(actual if unrelated is None else unrelated)
        try:
            actual.stdin.write(request)
            actual.stdin.close()
            actual.stdin=None
            connection=listener.accept(5)
            try:
                result=service.serve(connection,assert_peer_and_admission=lambda candidate:candidate==slot and admitted())
            except ValueError as exc:
                reason=str(exc)
                assert reason==outcomes.get(mode),(mode,reason)
            except OSError:
                assert mode in {"existingView","reopenDiffers","closeFailure"},mode
        finally:
            listener.close()
            raw,error=actual.communicate(timeout=20)
            original.close()
            if unrelated is not None:
                unrelated.terminate()
                unrelated.wait(timeout=5)
            owner.release_original(lambda settled:settled==scope and actual.returncode==0)
    assert not error and actual.returncode==0,(mode,error,actual.returncode)
    got=json.loads(raw)
    if mode=="ordinary":
        assert got["result"]==result and got["opened"]==got["closed"]==4 and result["pixels"]==9461760 and got["atCustody"] and got["hostGuards"]==7
    else:
        assert got["result"] is None and got["error"] and not got["atCustody"],got
        if mode=="existingView":
            assert not got["outputWasSaved"] and got["opened"]==got["closed"]==0 and got["error"]=="ZTF_ORION_WORKING_VIEW"
        if mode=="closeFailure":
            assert got["opened"]==got["closed"]==4 and got["error"]=="ORION_WINDOW_CLOSE_FAILED"
        if mode=="reopenDiffers":
            assert got["opened"]==got["closed"]==4 and got["error"]=="ZTF_ORION_WORKING_PIXEL_REREAD"
    if mode=="collision":
        assert issuer.output.read_bytes()==b"existing"
    return dict(case=mode,serverRefused=reason,clientRefused=got["error"],
                atCustody=got["atCustody"],hostGuards=got["hostGuards"],openedViews=got["opened"],closedViews=got["closed"],
                verifiedPixels=result["pixels"] if result else 0)


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="orion-working-",dir=HERE) as name:
        tmp=Path(name)
        template=tmp/"fixture-layout.xisf"
        template.write_bytes(data["good"])
        modes=("ordinary","collision","savedDiffers","reopenDiffers","existingView","foreignPeer","closeFailure")
        cases=[attempt(mode,tmp,template) for mode in modes]
    print(json.dumps(dict(cases=cases,realWindowsPipe=True,realFileCustody=True,windowApisSimulated=True,
        nativeAdmission=False,pixInsightStarted=False,scientificClosures=0),indent=2))
