from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep, time_ns
from uuid import uuid4

here=Path(__file__).parent
native=runpy.run_path(str(here/"padre_nativo.py"))
modules={role:native["load"](role) for role in native["MODULES"]}
entry=modules["entry"]
active=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
initial=active.read_bytes()


def require_error(call, expected):
    try:
        call()
    except ValueError as exc:
        assert str(exc)==expected,str(exc)
    else:
        raise AssertionError(expected)


def pin(raw):
    return sha256(raw).hexdigest()


def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()


with TemporaryDirectory(dir=here) as scratch:
    tmp=Path(scratch)
    profile=tmp/"profile.json"
    qt=tmp/"Qt6Core.fixture"
    qt.write_bytes(b"fixture for pinned DLL")
    image=tmp/"pixinsight.fixture"
    image.write_bytes(b"fixture for pinned image")
    entry={**entry,"IMAGE":image,"RUNTIME_PINS":{image:pin(image.read_bytes()),qt:pin(qt.read_bytes())}}
    candidate={**modules,"entry":entry}
    native["verified_profile"].__globals__["PROFILE"]=profile
    record=dict(schema="BKL046_PJSR_NATIVE_UI_PROFILE_V1",imageSha256=entry["RUNTIME_PINS"][image],
                windowClass="Fixture",selectors={
                    role:dict(automationId=role,name=role,className="FixtureControl")
                    for role in ("console","command","emptyWorkspace")
                })
    proof=canonical(record)
    profile_pin=pin(proof)
    precheck=lambda: native["verify_prerequisites"](profile_pin,candidate)
    require_error(precheck,"PJSR_NATIVE_UI_PROFILE_REQUIRED")
    profile.write_bytes(proof)
    assert precheck()[0]==record
    damaged={**record,"selectors":{**record["selectors"],"command":record["selectors"]["console"]}}
    profile.write_bytes(canonical(damaged))
    require_error(lambda: native["verify_prerequisites"](pin(profile.read_bytes()),candidate),
                  "PJSR_NATIVE_UI_SELECTOR_SCOPE")
    profile.write_bytes(proof)
    qt.write_bytes(b"changed")
    require_error(precheck,"WITNESS_NATIVE_PIN:Qt6Core.fixture")
    qt.write_bytes(b"fixture for pinned DLL")
    assert precheck()[0]==record

    scope=dict(operation=native["OPERATION"],reservation=str(uuid4()),request=uuid4().hex,
               nonce=uuid4().hex,session=2)
    folder=tmp/scope["reservation"]
    folder.mkdir()
    frame="f"*64
    window=dict(pid=234,hwnd=9001,session=2,creationFiletime="12344",windowClass="Fixture",
                title="PixInsight",threadId=32)
    grant=dict(milestone="BKL-046",operation=scope["operation"],reservation=scope["reservation"],
               activeSha256="a"*64,originalSha256="b"*64)
    binding=modules["terminal"]
    api=binding["proof_module"]()
    marker=api["expected_marker"](scope,frame)
    checks=[]
    posts=[]
    def observe(target,pause=0):
        assert target==window
        began=monotonic()
        sleep(pause)
        checks.append(pause)
        return dict(**{key:window[key] for key in api["IDENTITY"]}, consoleDocumentId="2,42",
                    transcript=marker+"\n",windowInteractionState="ReadyForUserInteraction",
                    consoleIdle=True,ownedModalWindows=0,otherVisibleWindows=0,visibleDataDocuments=0,
                    inspectionTime=began)
    evidence,revalidate=binding["bind_terminal"](folder,scope,frame,window,
        revalidate=lambda:dict(window),observe=observe,observe_again=lambda target:observe(target,1.7))
    now=lambda:time_ns()//1000000
    require_error(lambda:native["close_action_deadline"](now()+13000),"PJSR_PARENT_CLOSE_PERMIT_BUDGET")
    require_error(lambda:native["close_action_deadline"](now()-1),"PJSR_PARENT_CLOSE_PERMIT_BUDGET")
    close_once=modules["close"]["close_once"]
    close_once.__globals__["post"]=lambda *args:posts.append(args) or True
    began=monotonic()
    record=close_once(folder/"close-intent.json",scope=scope,grant=grant,
        frame_sha256=frame,expected_frame_sha256=frame,observed=window,terminal_evidence=evidence,
        revalidate=revalidate,deadline=native["close_action_deadline"](now()+15000))
    elapsed=monotonic()-began
    assert 5<elapsed<14 and checks==[0,0,1.7,1.7,1.7,1.7]
    assert len(posts)==1 and record["terminalEvidenceSha256"]==evidence["terminalEvidenceSha256"]

assert active.read_bytes()==initial
report=dict(prerequisites=["missing","valid","duplicateSelector","alteredDll"],delayedUiSamples=4,
            simulatedSampleDelaySeconds=1.7,observedSeconds=round(elapsed,3),shortPermitRejected=True,
            expiredRejected=True,mockedUi=True,mockedPost=True,canonicalUnchanged=True)
with Path(sys.argv[1]).open("x",encoding="utf-8") as file:
    json.dump(report,file,sort_keys=True)
print(json.dumps(report,sort_keys=True))