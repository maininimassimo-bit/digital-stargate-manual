"""Verify the assembled startup and all twelve listeners against one real process."""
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
from threading import Event
from uuid import uuid4

HERE=Path(__file__).parent
O=Path("O:/")
sys.path.insert(0,str(HERE))
from ammissione import LiveAdmission
from canale_scientifico import serve_bound_stage
from canali_padre import ParentChannels,Services
from conferma import HandoffConfirmation,OPERATION,PIPE_PREFIX
from custodia import PreparedHandoff,ENTRY_SHA256,encode
from fonte_r4 import ProcessWitness,ReadAuthority,identity,kernel
from gaia_pipe import GaiaChannel

NODE=sys.argv[1]
native=O/"BKL051-F06-bootstrap-compose-v1/package"
native_sources={
    "tools/scientific_transients/native_read_locks.py":"e87c2880ef4f089da9da8709c23080fc7a495746be3f429840193c6dfc393bca",
    "tools/scientific_transients/local_registry.py":"ca73d90a4039edac4f60fed12d08bd361baefbc3efe45e2520cccaf2fcc674f6",
    "tools/pixinsight/local_pilot/broker.py":"704e65f75ff65049046c31cbd99073ece665aa4bf529d47cf507c9615abeced4",
}
for leaf,expected_pin in native_sources.items():
    assert sha256((native/leaf).read_bytes()).hexdigest()==expected_pin
sys.path.insert(0,str(native))
from tools.scientific_transients.native_read_locks import NativeReadLocks,safe_path

ENTRY=O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/candidata-pjsr.js"

def digest(raw):
    return sha256(raw).hexdigest()

def creation(handle):
    values=[w.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(int(handle),*(ct.byref(it) for it in values)):
        raise ct.WinError(ct.get_last_error())
    return (values[0].dwHighDateTime<<32)|values[0].dwLowDateTime

def stop_fixture(process):
    if process.poll() is None:
        process.terminate()
    process.wait(timeout=5)

class FixtureStage:
    def __init__(self,protocol,scope,nonce):
        self.protocol,self.scope=protocol,scope
        tag=f"BKL046-ZTF-{protocol}:{scope['field']}:{nonce}"
        self.endpoint=PIPE_PREFIX+digest(tag.encode("ascii"))[:32]
        self.token=digest(("fixture "+tag).encode("ascii"))

    def launch_pin(self):
        return dict(endpoint=self.endpoint,tokenSha256=digest(self.token.encode("ascii")))

    def serve(self,pipe,*,assert_peer_and_admission):
        def dispatch(action,detail):
            assert action=="readback" and detail=={}
            return True
        return serve_bound_stage(pipe,protocol=self.protocol,scope=self.scope,token=self.token,
            live_seconds=10,assert_peer_and_admission=assert_peer_and_admission,dispatch=dispatch,completed=lambda:True)


def run(mode,base):
    base.mkdir()
    reservation,nonce=str(uuid4()),uuid4().hex
    root=base/reservation
    root.mkdir()
    sid=w.DWORD()
    assert kernel.ProcessIdToSessionId(os.getpid(),ct.byref(sid))
    scope=dict(operation=OPERATION,request="testimone-padre",reservation=reservation,session=sid.value,
            subjectSha256="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9")
    core={key:value for key,value in scope.items() if key!="subjectSha256"}
    invocations=dict(Orion="orion-fixture",M20="m20-fixture")
    slots={field:dict(core,field=field,invocation=invocation) for field,invocation in invocations.items()}
    descriptor="3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7"
    binding={**scope,"entrySha256":ENTRY_SHA256,"workRoot":root.as_posix(),"nonce":nonce}
    endpoint,xspd=(PIPE_PREFIX+uuid4().hex for _ in range(2))
    plan=dict(scope=scope,signedBindingSha256=digest(encode(binding)),nonce=nonce,endpoint=endpoint,xspdEndpoint=xspd,
        fields={field:dict(invocation=invocation,spfc=dict(inputFitsSha256=digest(field.encode("ascii"))))
                for field,invocation in invocations.items()})
    with ExitStack() as stack:
        def spawn(*args,**kwargs):
            proc=subprocess.Popen([NODE,*args],**kwargs)
            stack.callback(stop_fixture,proc)
            return proc
        keeper=spawn("-e","setTimeout(()=>{},25000)")
        custodian=ProcessWitness(keeper.pid,creation(keeper._handle),sid.value)
        kernel.GetCurrentProcess.restype=w.HANDLE
        parent=ProcessWitness(os.getpid(),creation(kernel.GetCurrentProcess()),sid.value)
        stack.callback(custodian.close)
        stack.callback(parent.close)
        active=json.dumps(dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=OPERATION,
            reservation=reservation,coordinatorPid=keeper.pid)).encode("ascii")
        recorded=json.dumps(dict(pid=parent.pid,creationFiletime=parent.creation,callerPid=os.getppid())).encode("ascii")
        records=dict(zip(("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json"),
            (active,active,recorded),strict=True))
        for name,value in records.items():
            (base/name).write_bytes(value)
        authority=ReadAuthority(base,directory_id=identity(base,directory=True),reservation=reservation,
            original=parent,guardian=custodian,caller_pid=os.getppid(),record_pins={k:digest(v) for k,v in records.items()})
        admitted=authority.read()
        custody=PreparedHandoff(admitted=admitted,signed_binding=binding,pjsr=ENTRY.read_bytes(),
            resolve=lambda _:plan,safe_path=safe_path,lock_files=NativeReadLocks,
            assert_live=lambda:authority.read()==admitted,verify_storage=lambda directory,old:directory==root and
                identity(root,directory=True)==old)
        pre=custody.handoff_receipt()
        proof={**pre,"descriptorSha256":descriptor,"nonce":nonce}
        conf=HandoffConfirmation(scope=scope,proof=proof,admitted=admitted,signed_plan_endpoints=(endpoint,xspd))
        pulse=LiveAdmission(scope=scope,admission=admitted,nonce=nonce,endpoints=(endpoint,xspd,conf.endpoint),seconds=10)
        gaia=GaiaChannel(nonce,(endpoint,xspd))
        spfc={field:FixtureStage("SPFC",dict(core,field=field,subjectSha256=scope["subjectSha256"],
            inputSha256=plan["fields"][field]["spfc"]["inputFitsSha256"]),nonce) for field in invocations}
        mars={field:FixtureStage("MARS",slot,nonce) for field,slot in slots.items()}
        ids={field:FixtureStage("IDENTITY",slot,nonce) for field,slot in slots.items()}
        orion=FixtureStage("ORION",slots["Orion"],nonce)
        if mode=="swapped":
            mars["Orion"],mars["M20"]=mars["M20"],mars["Orion"]
        show=Event()

        def mock_pipe(expect,reply,allow=False):
            def run_pipe(pipe,application,read):
                assert application.pid!=parent.pid and read()==admitted
                assert pipe.poll(3) and pipe.recv_bytes(128)==expect
                if allow and mode!="noConsent":
                    show.set()
                pipe.send_bytes(f"{len(reply):04x}".encode("ascii")+reply)
                return True
            return run_pipe

        def verify_handoff(original):
            assert app.process.pid==original.pid
            return {**custody.verify_original(app.process),"descriptorSha256":descriptor,"nonce":nonce}

        def capture_gaia(raw):
            return dict(catalogProfileVerified=True,queryCones=17,capture=dict(objectId="ntfs:"+"0"*16+":"+"0"*32,
                byteLength=len(raw),sha256=digest(raw)))

        kwargs=dict(plan=plan,admitted=admitted,services=Services(conf,pulse,gaia,spfc,mars,ids,orion),
            verify_handoff=verify_handoff,capture_gaia=capture_gaia,run_xspd=mock_pipe(b"fixture-xspd",b"XSPD"),
            run_terminal=mock_pipe(b"ready-for-M20",b"START-M20",allow=True),
            consent=lambda proposed,invocation:proposed==scope and invocation==invocations["M20"] and show.is_set())
        if mode=="swapped":
            try:
                ParentChannels(**kwargs)
            except ValueError as exc:
                assert str(exc)=="ZTF_SCRIPT_CHANNEL_DERIVATION"
            else:
                raise AssertionError("Swapped field channels")
            custody.abandon_before_launch()
            return dict(case=mode,refused="ZTF_SCRIPT_CHANNEL_DERIVATION",applicationStarted=False)
        channels=ParentChannels(**kwargs)
        opts=channels.startup_inputs()
        altered=channels.startup_inputs()
        altered["channels"]["spfc"]["Orion"]["endpoint"]=endpoint
        assert opts==channels.startup_inputs()
        mock_host=HERE/"host-testimone.js"
        sources=dict(entry=ENTRY,handoff=O/"BKL046-MARS-ZTF-V9-Handoff-PJSR-20261207/handoff.js",
            confirmer=O/"BKL046-MARS-ZTF-V9-Conferma-Padre-20261207/conferma.js",
            live=HERE/"ammissione.js",host=mock_host,
            reviewed_host_sha256="3ac08c33ce072ce8998e89b0a4d5041f7b33f4addad0db305cddaba369fab828")
        app=channels.stage_application(custody=custody,sources=sources,lock_files=NativeReadLocks,
            registered_parent=parent,read_live=authority.read,seconds=15)
        pin=custody.verify_before_launch()["startupScriptSha256"]
        opts.pop("resolved_plan")
        payload=dict(root=root.as_posix(),config=opts,scope=scope,proof=proof,startupSha256=pin)

        def spawn_on_root(path):
            assert path==root
            proc=spawn(str(HERE/"testimone.cjs"),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            proc.stdin.write(json.dumps(payload))
            proc.stdin.close()
            proc.stdin=None
            return proc
        result=refused=None
        with app:
            child=app.start(lambda pins:pins["startupScriptSha256"]==pin,spawn_on_root)
            try:
                result=app.finish_channels(10)
            except ValueError as exc:
                refused=str(exc.__cause__)
            result_raw,error=child.communicate(timeout=6)
            assert not error and child.returncode==0,(mode,error,result_raw)
            exit_proof=app.verify_exit()
            assert exit_proof["pid"]==child.pid and authority.read()==admitted
        custody.release_after_exit(child)
        got=json.loads(result_raw)
        if mode=="ordinary":
            assert len(result)==got["opened"]==got["closed"]==12 and got["result"] and refused is None,(result,got,refused)
        else:
            assert refused=="ZTF_PARENT_M20_NOT_ADMITTED" and result is None and not got["result"],(refused,got)
        return dict(case=mode,refused=refused,applicationStarted=True,completedChannels=len(result or {}),
                    opened=got["opened"],closed=got["closed"],verifiedApplicationExit=True)

if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="v9-parent-channels-",dir=HERE) as name:
        cases=[run(mode,Path(name)/mode) for mode in ("ordinary","noConsent","swapped")]
    print(json.dumps(dict(host=os.environ["COMPUTERNAME"],cases=cases,windowsPipesReal=True,
        channelLayoutBoundToLockedStartup=True,scientificCallbacksSimulated=True,
        canonicalAdmission=False,pixInsightStarted=False),indent=2))