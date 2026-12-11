"""Exercise the actual Orion/M20 terminal exchange on the same retained process handle."""
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import ctypes as ct
from ctypes import wintypes as w
import json
import os
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE=Path(__file__).parent
O=Path("O:/")
NODE=sys.argv[1]
sys.path.insert(0,str(HERE))
from conferma import OPERATION, PIPE_PREFIX
from custodia_ztf import ARTIFACTS,HeldArtifacts,identity
from fonte_r4 import ProcessWitness,kernel,ReadAuthority
from supervisori import Channel,SupervisorGroup
from terminale_padre import TerminalCoordinator

target=O/"BKL046-MARS-ZTF-riscontro-terminale-M20-20261204/verifica.py"
raw=target.read_bytes()
assert sha256(raw).hexdigest()=="09cd6504a8cf95da87d07015c5ce1e82cf1aebe8f06d9d22068752cc356b265c"
namespace={"__name__":"m20_terminal_fixture"}
old=sys.argv
try:
    sys.argv=[old[0],str(O),str(O),str(O),str(HERE)]
    exec(compile(raw,str(target),"exec"),namespace)
finally:
    sys.argv=old
native=O/"BKL051-F06-bootstrap-compose-v1/package"
native_sources={
    "tools/scientific_transients/native_read_locks.py":"e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca",
    "tools/scientific_transients/local_registry.py":"ca73d90a4039edac4f60fed12d08bd361baefbc3efe45e2520cccaf2fcc674f6",
    "tools/pixinsight/local_pilot/broker.py":"704e65f75ff65049046c31cbd99073ece665aa4bf529d47cf507c9615abeced4",
}
for leaf,expected_pin in native_sources.items():
    assert sha256((native/leaf).read_bytes()).hexdigest()==expected_pin
sys.path.insert(0,str(native))
from tools.scientific_transients.native_read_locks import _WindowsFiles,safe_path


def pin(data):
    return sha256(data).hexdigest()


def creation(handle):
    values=[w.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(int(handle),*(ct.byref(it) for it in values)):
        raise ct.WinError(ct.get_last_error())
    return values[0].dwHighDateTime<<32|values[0].dwLowDateTime


def stop_fixture(process):
    if process.poll() is None:
        process.terminate()
    process.wait(timeout=5)


def verify_case(mode,base):
    base.mkdir()
    reservation,nonce=str(uuid4()),uuid4().hex
    root=base/reservation
    root.mkdir()
    sid=w.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ct.byref(sid))
    core=dict(operation=OPERATION,request="testimone-terminale-padre",reservation=reservation,session=sid.value)
    scope=dict(core,subjectSha256="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9")
    invocation=dict(Orion="orion-fixture",M20="m20-fixture")
    slots={field:dict(core,field=field,invocation=inv) for field,inv in invocation.items()}
    plan=dict(scope=scope,nonce=nonce,launchDescriptorSha256="8"*64,signedBindingSha256="9"*64,
        xspd=dict(directory=root.as_posix()+"/"),
        fields={field:dict(invocation=inv,spfc=dict(inputFitsSha256=pin(field.encode("ascii"))))
                for field,inv in invocation.items()})
    bound=None
    with ExitStack() as stack:
        def spawn(*args,**kwargs):
            proc=subprocess.Popen([NODE,*args],**kwargs)
            stack.callback(stop_fixture,proc)
            return proc
        guardian=spawn("-e","setTimeout(()=>{},25000)")
        custodian=ProcessWitness(guardian.pid,creation(guardian._handle),sid.value)
        kernel.GetCurrentProcess.restype=w.HANDLE
        parent=ProcessWitness(os.getpid(),creation(kernel.GetCurrentProcess()),sid.value)
        stack.callback(custodian.close)
        stack.callback(parent.close)
        active=json.dumps(dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=OPERATION,
            reservation=reservation,coordinatorPid=guardian.pid)).encode("ascii")
        recorded=json.dumps(dict(pid=parent.pid,creationFiletime=parent.creation,callerPid=os.getppid())).encode("ascii")
        records=dict(zip(("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json"),
                         (active,active,recorded),strict=True))
        for name,value in records.items():
            (base/name).write_bytes(value)
        authority=ReadAuthority(base,directory_id=identity(base,directory=True),reservation=reservation,
            original=parent,guardian=custodian,caller_pid=os.getppid(),record_pins={name:pin(raw) for name,raw in records.items()})
        admitted=authority.read()

        def live(_):
            if bound is not None:
                bound.check()
            return authority.read()==admitted
        pins={}
        owner=HeldArtifacts(root,scope=core,invocations=invocation,safe_path=safe_path,api=_WindowsFiles(),
            assert_live=live,attested_identity=lambda slot,role,*_:pins[slot["field"],role])

        def pin_artifact(field,role,content):
            path=root/f"stage-{1 if field=='Orion' else 2}-{ARTIFACTS[role][0]}"
            path.write_bytes(content)
            pins[field,role]=identity(path)
            assert owner.read(slots[field],role,len(content),pin(content))==content
            return owner.stage_pin(slots[field],role)

        orion={name:pin_artifact("Orion",role,name.encode("ascii")) for name,role in (
            ("baseline","calibratedImage"),("model","model"),("treatment","treatedImage"),("gaia","gaiaObservation"))}
        artifacts=dict(before=pin_artifact("M20","calibratedImage",b"fixture baseline"),
            after=pin_artifact("M20","afterSnapshot",b"fixture baseline"),
            console=pin_artifact("M20","console",b"Fixture MGC failure, cause unverified."))
        claim=dict(artifacts=artifacts,attempted=True,modelValid=False,unexpectedModelFile=False,treatmentPublished=False,
            startOrdinal=1,endOrdinal=2)
        m20={**slots["M20"],"atlasSha256":namespace["ATLAS"],"channel":"R",
             "attempted":True,"validModel":False,"treatmentPublished":False,"startOrdinal":1,"endOrdinal":2,
             "source":artifacts["before"],"after":artifacts["after"],"console":artifacts["console"]}
        terminal=TerminalCoordinator(plan=plan,admitted=admitted,owner=owner,identity_for=lambda slot,role:pins[slot["field"],role],
            permit_m20=lambda _:mode!="noPermit",review_console=lambda *_:None,verify_diagnostic=lambda *_:False,
            verify_terminal=namespace["verify_terminal"],seconds=12)
        endpoint,progress=(PIPE_PREFIX+uuid4().hex for _ in range(2))
        terminal.record_stage("orion",None,dict(field="Orion",pixels=9461760,gridSamples=1089,source=orion["baseline"],
            model=orion["model"],artifact=orion["treatment"],treatmentSha256=orion["treatment"]["sha256"]))

        def stage(pipe,original,read):
            assert pipe.poll(4) and pipe.recv_bytes(128)==b"stage-m20-recorded"
            assert terminal.consent(scope,invocation["M20"]) and read()==admitted
            terminal.record_stage("mars","M20",m20)
            pipe.send_bytes(b"0002OK")
            return True

        group=SupervisorGroup([Channel("terminal",endpoint,terminal.serve),Channel("fixture-stage",progress,stage)],seconds=14)
        result=reason=None
        with group:
            proc=spawn(str(HERE/"testimone.cjs"),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            bound=ProcessWitness(proc.pid,creation(proc._handle),sid.value)
            stack.callback(bound.close)
            group.bind_application(application=bound,registered_parent=parent,read_live=authority.read,admission=admitted)
            packet=dict(mode=mode,endpoint=endpoint,progress=progress,orion=orion,claim=claim,
                binding={**slots["Orion"],"nonce":nonce,"descriptorSha256":plan["launchDescriptorSha256"]},
                invocation=invocation["M20"],finished=str(root/"fixture-finished"))
            proc.stdin.write(json.dumps(packet))
            proc.stdin.close()
            proc.stdin=None
            try:
                result=group.finish(10)
            except ValueError as exc:
                reason=str(exc.__cause__)
            (root/"fixture-finished").touch()
            raw,errors=proc.communicate(timeout=5)
            assert proc.returncode==0 and not errors,(mode,errors,raw)
        owner.release_original(lambda settled:settled==core and proc.returncode==0)
    got=json.loads(raw)
    transcript=None
    if mode=="ordinary":
        assert reason is None and got["verdict"]=="INCONCLUSIVE_MISSING_DIAGNOSTIC" and result["fixture-stage"],(reason,got,result)
        transcript=terminal.read_transcript()
        assert pin(transcript)==result["terminal"]["transcriptSha256"]
        assert json.loads(transcript)["pid"]==proc.pid
        path=root/"m20-terminal-transcript.json"
        path.write_bytes(transcript+b" ")
        try:
            terminal.read_transcript()
        except ValueError as exc:
            assert str(exc)=="ZTF_PARENT_TERMINAL_TRANSCRIPT"
        else:
            raise AssertionError("Tampered transcript reread")
    else:
        expected={"badOrion":"ZTF_ORION_CLAIM_DIFFERS","noPermit":"ZTF_PARENT_M20_PERMISSION",
            "wrongAck":"ZTF_PARENT_M20_ACK"}
        assert reason and (mode=="lostReadback" or expected[mode]==reason) and got["verdict"] is None,(mode,reason,got)
        assert not (root/"m20-terminal-transcript.json").exists(),mode
    return dict(case=mode,refused=reason,terminalOutcome=got["verdict"],transcriptSha256=pin(transcript) if transcript else None,
        m20Consent=terminal.consent(scope,invocation["M20"]),tamperedTranscriptRefused=transcript is not None)


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="v9-terminal-padre-",dir=HERE) as name:
        modes=("ordinary","badOrion","noPermit","wrongAck","lostReadback")
        cases=[verify_case(mode,Path(name)/mode) for mode in modes]
    print(json.dumps(dict(host=os.environ["COMPUTERNAME"],cases=cases,windowsPipesReal=True,ntfsCustodyReal=True,
        scientificArtifactsSimulated=True,nativeAdmission=False,pixInsightStarted=False),indent=2))