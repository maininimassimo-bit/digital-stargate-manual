"""Run the exact guardian with the real capture-and-close witness."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).parent
sys.path.insert(0,str(HERE))
from controllore_r4 import run_bound_attempt
from autorita_delegata import ControllerClaim
from conferma import wire


def run(root,mode):
    root.mkdir()
    state,work=root/"state",root/"work"
    state.mkdir()
    work.mkdir()
    argv=[sys.executable,"-I","-S","-B"]
    guard=argv+[str(HERE/"guardiano_testimone.py"),str(state),mode]
    signer_lab=HERE.parent/"test-firma"
    material_dir=root/"claims"
    material_dir.mkdir()
    raw=subprocess.run([sys.argv[1],str(signer_lab/"materiale-testimone.cjs")],
        input=wire(dict(directory=str(material_dir),start=dict(bindingSha256="c"*64))),
        capture_output=True,check=True,timeout=10)
    public_config=root/"configuration-lab.json"
    public_config.write_bytes(wire(json.loads(raw.stdout)["configuration"]))
    bridge=signer_lab/"ponte-stdio.cjs"
    signer=subprocess.Popen([sys.argv[1],str(bridge)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    controller=ControllerClaim(signer,json.loads(public_config.read_bytes()))
    parent=argv+[str(HERE/"padre_finestra.py"),str(state),str(work),sys.argv[1],mode,str(public_config),str(bridge)]
    result=reason=None
    binding_calls=[]
    def bind(read_live,proof):
        live=read_live()
        assert live["originalParentPid"]>0 and proof["action"]=="ACQUIRE"
        binding_calls.append(live["reservation"])
        return mode!="bindRefused" and controller.bind(read_live,proof)
    try:
        result=run_bound_attempt(guardian_argv=guard,parent_argv=parent,state=state,work_base=work,
            authorize_acquire=controller.acquire,
            bind_acquired_claim=bind,preflight=lambda:True,seconds=15)
    except ValueError as exc:
        reason=str(exc)
    finally:
        try:
            assert controller.shutdown()
        finally:
            signer.stdin.close()
            assert signer.wait(timeout=5)==0
    attempt=next(work.iterdir())
    assert binding_calls==[attempt.name]
    claim_paths=list(material_dir.glob("*.json"))
    assert len(claim_paths)==(1 if mode=="bindRefused" else 2)
    if mode=="bindRefused":
        assert reason=="ZTF_R4_CONTROLLER_CLAIM_BIND" and result is None
        assert (state/"active.json").exists() and not list(state.glob("*-released.json"))
        assert not list(attempt.iterdir())
    elif mode=="foreignReleaseClaim":
        assert reason=="ZTF_RELEASE_CLAIM_PIN" and result is None
        assert (attempt/"exit-release-evidence.json").is_file()
        assert (state/"active.json").exists() and not list(state.glob("*-released.json"))
    elif mode=="ordinary":
        assert reason is None and result and result["originalRecordsVerified"],(reason,result)
        assert json.loads((attempt/"observer-proof-lab.json").read_bytes())==dict(
            independentReadback=True,originalProcessIdentity=True,wrongParentRefused=True)
        assert result["exitEvidenceSha256"]==sha256((attempt/"exit-release-evidence.json").read_bytes()).hexdigest()
        assert result["releaseSha256"]==sha256((state/f"{result['reservation']}-released.json").read_bytes()).hexdigest()
        assert (attempt/"close-intent.json").exists() and not (state/"active.json").exists()
    else:
        assert reason=="ZTF_RELEASE_GUARDIAN_REPLY" and result is None,(reason,result)
        assert (state/"active.json").exists() and not list(state.glob("*-released.json"))
        assert not (attempt/"close-intent.json").exists() and not (attempt/"exit-release-evidence.json").exists()
        failure=json.loads((attempt/"esito-negativo-lab.json").read_bytes())
        expected_error={"observerWindowDrift":"ZTF_OBSERVER_CLOSE_WINDOW",
                        "observerOriginalDrift":"ZTF_NATIVE_ORIGINAL_DRIFT"}.get(mode,
                        "ZTF_CLOSE_PARENT_TERMINAL_VERIFICATION")
        assert failure==dict(reason=expected_error,originalStillLive=True),failure
    return dict(case=mode,reason=reason,releaseVerified=result is not None,signedClaimRecords=len(claim_paths),
                independentReadback=(attempt/"observer-proof-lab.json").is_file(),
                originalPublished=(attempt/"native-original.json").is_file(),
                closeIntentPresent=(attempt/"close-intent.json").exists())


with tempfile.TemporaryDirectory(prefix="lab-r4-window-",dir=HERE) as name:
    cases=[run(Path(name)/mode,mode) for mode in ("ordinary","badReadback","foreignPid","bindRefused","foreignReleaseClaim","observerWindowDrift","observerOriginalDrift")]
print(json.dumps(dict(cases=cases,realQtWindow=True,realSupervisorCapture=True,actualR4Guardian=True,
    syntheticScienceTranscript=True,fixtureEd25519=True,canonicalRegistryWritten=False,nativeAdmission=False,
    pixInsightStarted=False)))
