"""Run the SPFC hooks over a real local pipe and protect the serialized XISF."""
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
PREVIOUS=O/"BKL046-MARS-ZTF-V9-Hook-SPFC-20261207"
NODE=sys.argv[1]
fixture=PREVIOUS/"collauda.py"
assert sha256(fixture.read_bytes()).hexdigest()=="b63c74b095aea32c26ef88b3974a9f1be5ca482c859d39592cefb769b60599b3"
assert sha256((HERE/"spfc_hooks.js").read_bytes()).hexdigest()=="784aac82a57a358a15fbd01bf388015fc1eaf592a83e5ff43f69cad3b5815218"
cells=runpy.run_path(str(fixture))
safe,api=cells["safe"],cells["api"]
custody,stage=cells["custody"],cells["stage"]
module=cells["module"]
server=runpy.run_path(str(HERE/"spfc_supervisore.py"))


def load(path,pin):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==pin
    code={"__name__":"spfc_pipe_fixture","__file__":str(path)}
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


def attempt(mode,base,field="Orion"):
    root=base/str(uuid4())
    root.mkdir()
    session=w.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ct.byref(session))
    scope=dict(operation=cells["FAMILY"],reservation=root.name,session=session.value,request="testimone-spfc")
    invocations=dict(Orion="orion-fixture",M20="m20-fixture")
    slot={**scope,"field":field,"invocation":invocations[field]}
    source_sha=cells["source_sha"]
    expected_context={**scope,"field":field,"inputSha256":source_sha}
    expected={"badOrder":"ZTF_SPFC_SUPERVISOR_ORDER","changedChunk":"ZTF_SPFC_SUPERVISOR_PIN",
        "foreignScope":"ZTF_SPFC_SUPERVISOR_SCOPE","foreignPeer":"ZTF_SPFC_SUPERVISOR_AUTHORITY",
        "lostLease":"ZTF_SPFC_SUPERVISOR_AUTHORITY","badOrdinal":"ZTF_SPFC_SUPERVISOR_ORDINAL",
        "storedDiffers":"SPFC_XISF_PROPERTY_VALUE","m20NoConsent":"ZTF_SPFC_SUPERVISOR_SOURCE"}
    identity={}
    unrelated=None
    checks=0
    def admitted():
        nonlocal checks
        checks+=1
        original.check()
        pid=w.ULONG()
        return bool(peer(connection.fileno(),ct.byref(pid))) and pid.value==original.pid and (
            mode!="lostLease" or checks<10)
    def live(candidate):
        return candidate==slot and admitted()
    def register(candidate,role,file_id):
        assert candidate==slot and role=="calibratedImage"
        identity["file"]=file_id

    owner=custody["HeldArtifacts"](root,scope=scope,invocations=invocations,safe_path=safe,api=api,
        assert_live=live,attested_identity=lambda *_:identity["file"])
    baseline=module["SpfcBaseline"](root=root,slot=slot,source_sha256=source_sha,
        owner=owner,api=api,safe_path=safe,identity=custody["identity"],verified_stage=stage.verified_stage,
        property_types={stage.PREFIX+name:kind for name,(kind,_) in stage.TYPES.items()},
        assert_live=live,assert_source=lambda candidate,pin:candidate==slot and pin==source_sha,register=register)
    plan=dict(field=field,inputFits="fixture.fits",inputFitsSha256=source_sha,outputXisf=baseline.output.as_posix(),
        grayFilterName=module["FILTER"],deviceQECurveName=module["QE"])
    nonce=uuid4().hex
    phases=[]
    def spectrum(candidate,phase):
        phases.append(phase)
        return candidate==expected_context
    supervisor=server["SpfcSupervisor"](scope=scope,plan=plan,nonce=nonce,used_endpoints=(),baseline=baseline,
        source=lambda candidate,_:candidate==expected_context and mode!="m20NoConsent",
        spectra=spectrum,live_seconds=20)
    staged=root/"fixture.xisf"
    staged.write_bytes(cells["damaged"] if mode=="storedDiffers" else cells["normal"])
    request=json.dumps(dict(mode=mode,scope=scope,plan=plan,nonce=nonce,pin=supervisor.launch_pin(),
                            observation=cells["nominal"],staged=str(staged)))
    result=None
    reason=None
    with LocalPipe(supervisor.endpoint) as listener:
        listener.begin_accept()
        actual=subprocess.Popen([NODE,str(HERE/"testimone.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,text=True)
        if mode=="foreignPeer":
            unrelated=subprocess.Popen([NODE,"-e","setTimeout(()=>{},10000)"])
        original=observe(actual if unrelated is None else unrelated)
        try:
            actual.stdin.write(request)
            actual.stdin.close()
            actual.stdin=None
            connection=listener.accept(5)
            try:
                result=supervisor.serve(connection,assert_peer_and_admission=lambda candidate:
                    candidate==expected_context and admitted())
            except ValueError as exc:
                reason=str(exc)
                assert reason==expected[mode],(mode,reason)
            except OSError:
                if mode!="fakeReceipt":
                    raise
            if result is not None:
                try:
                    with baseline.output.open("r+b"):
                        pass
                except PermissionError:
                    pass
                else:
                    raise AssertionError("SPFC output lost custody")
        finally:
            listener.close()
            raw,error=actual.communicate(timeout=10)
            original.close()
            if unrelated is not None:
                unrelated.terminate()
                unrelated.wait(timeout=5)
            baseline.release_pending_after_exit(lambda:actual.returncode==0)
            owner.release_original(lambda settled:settled==scope and actual.returncode==0)
    assert not error and actual.returncode==0,(mode,error,actual.returncode)
    got=json.loads(raw)
    if mode=="ordinary":
        assert got["result"]==result and result["verifiedProperties"]==7 and phases==["before","after"]
    else:
        assert got["result"] is None and got["error"],got
        if mode=="fakeReceipt":
            assert got["error"]=="ZTF_SPFC_TRANSPORT_REPLY"
    return dict(case=mode,field=field,serverRefused=reason,clientAccepted=got["result"] is not None,
                verifiedProperties=result["verifiedProperties"] if result else 0)


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="spfc-pipe-",dir=HERE) as name:
        modes=("ordinary","badOrder","changedChunk","foreignScope","foreignPeer",
               "lostLease","badOrdinal","storedDiffers","fakeReceipt")
        results=[attempt(mode,Path(name)) for mode in modes]
        results.extend(attempt(mode,Path(name),"M20") for mode in ("ordinary","m20NoConsent"))
    print(json.dumps(dict(cases=results,realWindowsPipe=True,realFileCustody=True,
        spectralAndRuntimeFixtures=True,nativeAdmission=False,pixInsightStarted=False,scientificClosures=0),indent=2))
