"""Run the v9 Gaia source, process-bound local pipe and real NTFS Gaia receipt."""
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
P=O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata"
NODE=sys.argv[1]
FAMILY="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
SUBJECT="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9"
DESCRIPTOR="3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7"


def exact(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def load(path,pin):
    code={"__name__":"pinned_gaia_test","__file__":str(path)}
    exec(compile(exact(path,pin),str(path),"exec"),code)
    return code


server=runpy.run_path(str(HERE/"gaia_pipe.py"))
gaia=load(R/"gaia_attestation.py","146b8ead9b48d5486f706cc4e2fd465ba9591356d9691ba813347b007590b68c")
custody=load(R/"custodia_ztf.py","d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea")
custody["ARTIFACTS"]["gaiaObservation"]=("gaia-observation.json",8192)
r4=load(R/"fonte_r4.py","51b1742f1382f90c47a7674d79b35ea1391c90c955ff0d91223e3cb126871f08")
kernel=r4["kernel"]
peer=kernel.GetNamedPipeClientProcessId
peer.argtypes=(w.HANDLE,ct.POINTER(w.ULONG))
peer.restype=w.BOOL
LocalPipe=load(O/"BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
    "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d")["LocalPipe"]
locks=load(O/"BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py",
    "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d")
safe,api=locks["load_windows_io"](O/"BKL051-F06-bootstrap-compose-v1/package")
geometry=json.loads(exact(P/"geometria-coni.json","16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740"))
catalog=[f"U:/coordinatore-r4-bkl046/Gaia-DR3-SP-PixInsight-small-1.0.0/gdr3sp-1.0.0-s-{index:02}.xpsd" for index in range(1,5)]
cone_ids=[cone["id"] for field in ("Orion","M20") for cone in geometry["offlineSearchFootprints"][field]["cones"]]
bundle=P/"candidata-pjsr.js"
exact(bundle,"ac33cabfbdb7ffa43f3b256c13a090fe80b63f48a4dba73bd438afb762dd7523")


def observe(process):
    times=[w.FILETIME() for _ in range(4)]
    session=w.DWORD()
    if not kernel.GetProcessTimes(int(process._handle),*(ct.byref(it) for it in times)) or not kernel.ProcessIdToSessionId(process.pid,ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    creation=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime
    return r4["ProcessWitness"](process.pid,creation,session.value)


def attempt(mode,base):
    reservation=str(uuid4())
    root=base/reservation
    root.mkdir()
    session=w.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ct.byref(session))
    scope=dict(operation=FAMILY,reservation=reservation,request="gaia-fixture",session=session.value)
    invocations=dict(Orion="orion-fixture",M20="m20-fixture")
    slot={**scope,"field":"Orion","invocation":invocations["Orion"]}
    nonce=uuid4().hex
    channel=server["GaiaChannel"](nonce,())
    input=json.dumps(dict(mode=mode,scope={**scope,"subjectSha256":SUBJECT},nonce=nonce,pin=channel.launch_pin(),
        bundle=str(bundle),descriptor=DESCRIPTOR,geometry=geometry,catalog=catalog))
    expected={"changedChunk":"ZTF_GAIA_CHANNEL_EVIDENCE_PIN","otherScope":"GAIA_SCOPE",
       "foreignPeer":"ZTF_GAIA_CHANNEL_AUTHORITY","leaseLost":"ZTF_GAIA_CHANNEL_AUTHORITY"}
    reason=None
    capture=None
    identified={}
    checks=0
    unrelated=None
    with LocalPipe(channel.endpoint) as listener:
        listener.begin_accept()
        actual=subprocess.Popen([NODE,str(HERE/"testimone.cjs")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,text=True)
        if mode=="foreignPeer":
            unrelated=subprocess.Popen([NODE,"-e","setTimeout(()=>{},10000)"])
        original=observe(actual if unrelated is None else unrelated)
        try:
            actual.stdin.write(input)
            actual.stdin.close()
            actual.stdin=None
            connection=listener.accept(5)
            def live():
                nonlocal checks
                checks+=1
                original.check()
                pid=w.ULONG()
                return bool(peer(connection.fileno(),ct.byref(pid))) and pid.value==original.pid and (
                    mode!="leaseLost" or checks<3)
            owner=custody["HeldArtifacts"](root,scope=scope,invocations=invocations,safe_path=safe,api=api,
                assert_live=lambda candidate:candidate==slot and live(),attested_identity=lambda *_:identified["file"])
            def capture_observation(raw):
                def created(candidate,role,file_id):
                    assert candidate==slot and role=="gaiaObservation"
                    identified["file"]=file_id
                receipt=gaia["capture_observation"](raw,root=root,slot=slot,subject_sha256=SUBJECT,
                    descriptor_sha256=DESCRIPTOR,nonce=nonce,paths=catalog,cone_ids=cone_ids,
                    owner=owner,safe_path=safe,assert_live=lambda candidate:candidate==slot and live(),
                    stat_identity=custody["stat_identity"],bind_created=created)
                try:
                    with (root/"stage-1-gaia-observation.json").open("r+b"):
                        pass
                except PermissionError:
                    pass
                else:
                    raise AssertionError("Gaia artifact not held before reply")
                return receipt
            try:
                capture=channel.serve(connection,assert_peer_and_admission=live,capture_observation=capture_observation)
            except ValueError as exc:
                reason=str(exc)
                assert reason==expected[mode],(mode,reason)
            else:
                assert mode not in expected
        finally:
            listener.close()
            raw,error=actual.communicate(timeout=10)
            original.close()
            if unrelated is not None:
                unrelated.terminate()
                unrelated.wait(timeout=5)
        assert not error and actual.returncode==0,(mode,error,actual.returncode)
        got=json.loads(raw)
        assert got["queries"]==17 and got["contacts"]==1,got
        if mode=="ordinary":
            assert got["result"]["capture"]==capture and got["error"] is None
            assert got["frames"]>=3
        else:
            assert got["result"] is None and got["error"],got
            if mode=="fakeReceipt":
                assert got["error"]=="ZTF_GAIA_CHANNEL_RECEIPT"
        owner.release_original(lambda admitted:admitted==scope and actual.returncode==0)
        if capture is not None:
            with (root/"stage-1-gaia-observation.json").open("r+b"):
                pass
    return dict(case=mode,reason=reason,clientAccepted=got["result"] is not None,verifiedCones=17,
                artifactHeld=capture is not None,frames=got["frames"])


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="gaia-hook-",dir=HERE) as tmp:
        modes=("ordinary","changedChunk","otherScope","foreignPeer","leaseLost","fakeReceipt")
        results=[attempt(mode,Path(tmp)) for mode in modes]
    print(json.dumps(dict(cases=results,realWindowsPipe=True,realFileCustody=True,gaiaApiSimulated=True,
                          canonicalAdmissionRequested=False,pixInsightStarted=False,scientificClosures=0),indent=2))
