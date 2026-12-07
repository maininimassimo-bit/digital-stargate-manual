"""Run the confirmation protocol across Windows processes, with no production admission."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
import tempfile
from pathlib import Path
import runpy
import subprocess
import sys
from uuid import uuid4

HERE=Path(__file__).parent
O=Path("O:/")
server=runpy.run_path(str(HERE/"conferma.py"))
node=sys.argv[1]


def load(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    result={"__name__":"pinned_handoff_test","__file__":str(path)}
    exec(compile(raw,str(path),"exec"),result)
    return result


LocalPipe=load(O/"BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
    "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d")["LocalPipe"]
r4=load(O/"BKL046-MARS-ZTF-Catena-R4-Terminale-NTFS-v2-20261206/fonte_r4.py",
    "51b1742f1382f90c47a7674d79b35ea1391c90c955ff0d91223e3cb126871f08")
kernel=r4["kernel"]
package=O/"BKL051-F06-bootstrap-compose-v1/package"
for leaf, pin in {
    "tools/scientific_transients/native_read_locks.py":"e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca",
    "tools/scientific_transients/local_registry.py":"ca73d90a4039edac4f60fed12d08bd361baefbc3efe45e2520cccaf2fcc674f6",
    "tools/pixinsight/local_pilot/broker.py":"704e65f75ff65049046c31cbd99073ece665aa4bf529d47cf507c9615abeced4",
}.items():
    assert sha256((package/leaf).read_bytes()).hexdigest()==pin
sys.path.insert(0,str(package))
from tools.scientific_transients.native_read_locks import NativeReadLocks


def pin_process(process):
    times=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    if not kernel.GetProcessTimes(int(process._handle),*(ct.byref(it) for it in times)) or not kernel.ProcessIdToSessionId(process.pid,ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    creation=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime
    return r4["ProcessWitness"](process.pid,creation,session.value)


def attempt(mode, directory, staged, locks):
    session=w.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ct.byref(session))
    reservation=directory.name
    scope=dict(operation=server["OPERATION"],reservation=reservation,request="witness-handoff",
        session=session.value,subjectSha256="a"*64)
    proof=dict(entrySha256=staged["candidata-pjsr.js"],bindingSha256=staged["piano-firmato.json"],
        resolvedPlanSha256=staged["piano-risolto.json"],
        descriptorSha256="e"*64,root=directory.as_posix(),nonce=uuid4().hex)
    admitted={key:scope[key] for key in ("operation","session","reservation")}
    admitted.update(activeSha256="1"*64,originalSha256="2"*64,originalParentPid=os.getpid())
    case=server["HandoffConfirmation"](scope=scope,proof=proof,admitted=admitted,signed_plan_endpoints=())
    wire_proof={**proof,"resolvedPlanSha256":"0"*64} if mode=="foreignRequest" else proof
    request=json.dumps(dict(scope=scope,proof=wire_proof,pin=case.launch_pin(),mode=mode))
    reads=0

    def current():
        nonlocal reads
        reads+=1
        if mode=="leaseDrift" and reads==2:
            return {**admitted,"activeSha256":"0"*64}
        return admitted.copy()

    def held(original):
        original.check()
        locks.verify()
        if mode=="custodyDrift":
            return {**proof,"entrySha256":"0"*64}
        return proof.copy()

    expected={
        "foreignPeer":"ZTF_HANDOFF_FOREIGN_PEER",
        "foreignRequest":"ZTF_HANDOFF_REQUEST_MISMATCH",
        "leaseDrift":"ZTF_HANDOFF_ADMISSION_DRIFT",
        "custodyDrift":"ZTF_HANDOFF_CUSTODY_DRIFT",
    }
    unrelated=None
    with LocalPipe(case.endpoint) as listener:
        listener.begin_accept()
        actual=subprocess.Popen([node,str(HERE/"testimone.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,text=True)
        try:
            if mode=="foreignPeer":
                unrelated=subprocess.Popen([node,"-e","setTimeout(()=>{},15000)"])
            with_original=unrelated if unrelated is not None else actual
            witness=pin_process(with_original)
            try:
                actual.stdin.write(request)
                actual.stdin.close()
                actual.stdin=None
                pipe=listener.accept(5)
                try:
                    case.confirm(pipe,original=witness,read_live=current,verify_held=held)
                except ValueError as exc:
                    assert str(exc)==expected[mode],(mode,exc)
                else:
                    assert mode not in expected,mode
                    try:
                        case.confirm(pipe,original=witness,read_live=current,verify_held=held)
                    except ValueError as exc:
                        assert str(exc)=="ZTF_HANDOFF_CONFIRMATION_REPLAY"
                    else:
                        raise AssertionError("Server replay")
            finally:
                witness.close()
        finally:
            listener.close()
            raw,error=actual.communicate(timeout=10)
            if unrelated is not None:
                unrelated.terminate()
                unrelated.wait(timeout=5)
        assert not error and actual.returncode==0,(mode,error,actual.returncode)
        got=json.loads(raw)
        if mode in {"ordinary","unicodePath"}:
            assert got=={"ok":True,"replay":True},got
        elif mode=="substitutedReceipt":
            assert got=={"error":"ZTF_HANDOFF_CONFIRMATION_RECEIPT_PIN"},got
        else:
            assert "error" in got and "ok" not in got,got
    return dict(case=mode,serverRefused=expected.get(mode),clientAccepted=got.get("ok",False),
                genuinePidObserved=mode!="foreignPeer")


if __name__=="__main__":
    modes=("ordinary","unicodePath","foreignPeer","foreignRequest","leaseDrift","custodyDrift","substitutedReceipt")
    cases=[]
    for mode in modes:
        with tempfile.TemporaryDirectory(prefix="v9-conferma-",dir=HERE) as name:
            base=Path(name)/"données" if mode=="unicodePath" else Path(name)
            folder=base/str(uuid4())
            folder.mkdir(parents=True)
            entry=(O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/candidata-pjsr.js").read_bytes()
            assert sha256(entry).hexdigest()=="ac33cabfbdb7ffa43f3b256c13a090fe80b63f48a4dba73bd438afb762dd7523"
            payload={"candidata-pjsr.js":entry,"piano-firmato.json":b'{"fixture":true}',
                     "piano-risolto.json":b'{"resolvedFixture":true}'}
            pinned={file:sha256(raw).hexdigest() for file,raw in payload.items()}
            for file,raw in payload.items():
                (folder/file).write_bytes(raw)
            held=NativeReadLocks([dict(path=(folder/file).as_posix(),sha256=pinned[file],byteLength=len(raw))
                                  for file,raw in payload.items()],guard=lambda:True)
            try:
                cases.append(attempt(mode,folder,pinned,held))
            finally:
                held.release()
    print(json.dumps(dict(cases=cases,processAndPipeReal=True,fileCustodyReverified=True,
        admissionCallbackSimulated=True,planFixture=True,nativeAdmission=False,pixInsightStarted=False),indent=2))
