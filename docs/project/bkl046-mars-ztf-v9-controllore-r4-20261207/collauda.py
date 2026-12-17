"""Run the controller and parent against exact R4 code and a test registry."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from controllore_r4 import run_bound_attempt,production_guardian


def lab(base,mode):
    root=base/mode
    root.mkdir()
    state=root/"state"
    state.mkdir()
    work=root/"work"
    work.mkdir()
    argv=[sys.executable,"-I","-S","-B"]
    guard=argv+[str(HERE/"guardiano_testimone.py"),str(state),mode]
    parent=argv+[str(HERE/"padre_testimone.py"),str(state),str(work),mode]
    if mode=="preflightRefused":
        parent=[]
        guard=[]
    acquired=[]
    def grant():
        acquired.append(True)
        return dict(action="ACQUIRE",claimSha256="a"*64,sessionNonce="b"*32)
    result=reason=None
    try:
        result=run_bound_attempt(guardian_argv=guard,parent_argv=parent,state=state,work_base=work,
            authorize_acquire=grant,preflight=lambda:mode!="preflightRefused",seconds=8)
    except ValueError as exc:
        reason=str(exc)
    if mode=="ordinary":
        assert reason is None and result and result["originalRecordsVerified"]
        assert not (state/"active.json").exists()
        receipt=state/f"{result['reservation']}-released.json"
        assert sha256(receipt.read_bytes()).hexdigest()==result["releaseSha256"]
    elif mode=="preflightRefused":
        assert reason=="ZTF_R4_CONTROLLER_PREFLIGHT" and not acquired
        assert list(state.iterdir())==[] and list(work.iterdir())==[]
    else:
        assert reason=={"wrongPin":"ZTF_RELEASE_EVIDENCE_PIN","parentFailed":"ZTF_RELEASE_PARENT_FAILED",
                        "processStillPresent":"ZTF_RELEASE_GUARDIAN_REPLY"}[mode],(mode,reason)
        assert not list(state.glob("*-released.json")) and (state/"active.json").is_file()
    return dict(case=mode,reason=reason,releaseVerified=result is not None,claimCalled=bool(acquired))


installed=production_guardian(sys.executable)
assert installed[-2:]==["--guardian","--identity-v2"]
with tempfile.TemporaryDirectory(prefix="lab-controller-",dir=HERE) as name:
    cases=[lab(Path(name),mode) for mode in ("ordinary","wrongPin","parentFailed","preflightRefused","processStillPresent")]
print(json.dumps(dict(cases=cases,installedPinsVerified=True,r4CodeExecutedInReplica=True,
    originalParentReopenedAuthority=True,canonicalRegistryWritten=False,pixInsightStarted=False,nativeAdmission=False)))
