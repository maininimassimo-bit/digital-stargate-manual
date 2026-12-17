"""Run the exact guardian with the real capture-and-close witness."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from controllore_r4 import run_bound_attempt


def run(root,mode):
    root.mkdir()
    state,work=root/"state",root/"work"
    state.mkdir()
    work.mkdir()
    argv=[sys.executable,"-I","-S","-B"]
    guard=argv+[str(HERE/"guardiano_testimone.py"),str(state),mode]
    parent=argv+[str(HERE/"padre_finestra.py"),str(state),str(work),sys.argv[1],mode]
    result=reason=None
    try:
        result=run_bound_attempt(guardian_argv=guard,parent_argv=parent,state=state,work_base=work,
            authorize_acquire=lambda:dict(action="ACQUIRE",claimSha256="a"*64,sessionNonce="b"*32),
            preflight=lambda:True,seconds=15)
    except ValueError as exc:
        reason=str(exc)
    attempt=next(work.iterdir())
    if mode=="ordinary":
        assert reason is None and result and result["originalRecordsVerified"],(reason,result)
        assert result["exitEvidenceSha256"]==sha256((attempt/"exit-release-evidence.json").read_bytes()).hexdigest()
        assert result["releaseSha256"]==sha256((state/f"{result['reservation']}-released.json").read_bytes()).hexdigest()
        assert (attempt/"close-intent.json").exists() and not (state/"active.json").exists()
    else:
        assert reason=="ZTF_RELEASE_GUARDIAN_REPLY" and result is None,(reason,result)
        assert (state/"active.json").exists() and not list(state.glob("*-released.json"))
        assert not (attempt/"close-intent.json").exists() and not (attempt/"exit-release-evidence.json").exists()
        failure=json.loads((attempt/"esito-negativo-lab.json").read_bytes())
        assert failure==dict(reason="ZTF_CLOSE_PARENT_TERMINAL_VERIFICATION",originalStillLive=True),failure
    return dict(case=mode,reason=reason,releaseVerified=result is not None,
                expectedTerminalRejection=mode!="ordinary",
                closeIntentPresent=(attempt/"close-intent.json").exists())


with tempfile.TemporaryDirectory(prefix="lab-r4-window-",dir=HERE) as name:
    cases=[run(Path(name)/mode,mode) for mode in ("ordinary","badReadback","foreignPid")]
print(json.dumps(dict(cases=cases,realQtWindow=True,realSupervisorCapture=True,actualR4Guardian=True,
    syntheticScienceTranscript=True,fixtureEd25519=True,canonicalRegistryWritten=False,nativeAdmission=False,
    pixInsightStarted=False)))
