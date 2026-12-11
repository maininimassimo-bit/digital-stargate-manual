"""Exercise concurrent, original-bound channels against a separate NTFS registry."""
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
sys.path.insert(0,str(HERE))
from ammissione import LiveAdmission
from applicazione import ApplicationSupervisor
from custodia import PreparedHandoff,ENTRY_SHA256,encode
from conferma import PIPE_PREFIX
from orion_supervisore import OrionSupervisor
from fonte_r4 import OPERATION, ProcessWitness, ReadAuthority, identity, kernel
from supervisori import Channel, SupervisorGroup

NODE=sys.argv[1]
O=Path("O:/")
ENTRY=O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/candidata-pjsr.js"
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


def creation(handle):
    values=[w.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(int(handle),*(ct.byref(it) for it in values)):
        raise ct.WinError(ct.get_last_error())
    return (values[0].dwHighDateTime<<32)|values[0].dwLowDateTime


def stop_fixture(process):
    if process.poll() is None:
        process.terminate()
    process.wait(timeout=5)


def run(mode, root):
    root.mkdir()
    reservation=str(uuid4())
    nonce=uuid4().hex
    session=w.DWORD()
    if not kernel.ProcessIdToSessionId(os.getpid(),ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    scope=dict(operation=OPERATION,request="testimone-concorrente",reservation=reservation,
        session=session.value,subjectSha256="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9")

    with ExitStack() as stack:
        def spawn(*args,**kwargs):
            proc=subprocess.Popen([NODE,*args],**kwargs)
            stack.callback(stop_fixture,proc)
            return proc

        guardian=spawn("-e","setTimeout(()=>{},25000)")
        kernel.GetCurrentProcess.restype=w.HANDLE
        registered=ProcessWitness(os.getpid(),creation(kernel.GetCurrentProcess()),session.value)
        stack.callback(registered.close)

        custodian=ProcessWitness(guardian.pid,creation(guardian._handle),session.value)
        stack.callback(custodian.close)
        active=json.dumps(dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=OPERATION,
            reservation=reservation,coordinatorPid=guardian.pid)).encode("ascii")
        recorded=json.dumps(dict(pid=registered.pid,creationFiletime=registered.creation,
            callerPid=os.getppid())).encode("ascii")
        records=dict(zip(("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json"),
            (active,active,recorded),strict=True))
        for name,value in records.items():
            (root/name).write_bytes(value)
        authority=ReadAuthority(root,directory_id=identity(root,directory=True),reservation=reservation,
            original=registered,guardian=custodian,caller_pid=os.getppid(),
            record_pins={name:sha256(raw).hexdigest() for name,raw in records.items()})
        admitted=authority.read()
        slot={key:scope[key] for key in ("operation","request","reservation","session")}
        slot.update(field="Orion",invocation="fixture-orion")
        artifact=dict(sha256="b"*64,byteLength=4,objectId="stage-fixture")
        saved=dict(artifact=artifact,pixels=7,medianEncoded=0.25)

        class TreatmentFixture:
            def reserve(self, *, baseline, model, output):
                assert (baseline,model,output)==("baseline","model","output")
                if mode=="revoked":
                    (root/f"{reservation}-released.json").write_bytes(b"fixture")

            def verify_saved(self,claim):
                assert claim=={"sha256":artifact["sha256"],"byteLength":artifact["byteLength"]}
                return saved

            def confirm_saved(self,proof):
                assert proof==saved
                return dict(verified="STAGE_VERIFIED")

        service=OrionSupervisor(scope=slot,nonce=nonce,used_endpoints=(),treatment=TreatmentFixture(),live_seconds=8)
        pulse=LiveAdmission(scope=scope,admission=admitted,nonce=nonce,endpoints=(service.endpoint,),seconds=10)

        def live(pipe,original,read):
            return pulse.serve(pipe,original=original,read_live=read)

        def stage(pipe,original,read):
            return service.serve(pipe,assert_peer_and_admission=lambda candidate:candidate==slot and read()==admitted)

        channels=[Channel("live",pulse.endpoint,live),Channel("stage",service.endpoint,stage)]
        work=root/reservation
        work.mkdir()
        binding={**scope,"entrySha256":ENTRY_SHA256,"workRoot":work.as_posix()}
        def resolve(row):
            return dict(scope=scope,signedBindingSha256=sha256(encode(row)).hexdigest())
        prepared=PreparedHandoff(admitted=admitted,signed_binding=binding,pjsr=ENTRY.read_bytes(),
            resolve=resolve,safe_path=safe_path,lock_files=NativeReadLocks,
            assert_live=lambda:authority.read()==admitted,
            verify_storage=lambda directory,old:directory==work and identity(work,directory=True)==old)
        startup=(HERE/"testimone.cjs").read_bytes()
        prepared.stage_startup(startup,sha256(startup).hexdigest(),NativeReadLocks)
        pins=prepared.verify_before_launch()
        payload=json.dumps(dict(mode=mode,scope=scope,nonce=nonce,pin=pulse.launch_pin(),
            stage=service.launch_pin(),slot=slot))
        launches=0
        def start_client(directory):
            nonlocal launches
            launches+=1
            if mode=="foreign":
                return spawn("-e","process.stdin.resume();",stdin=subprocess.PIPE)
            child=spawn(str(directory/"avvio-native.js"),stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            give_payload(child,payload)
            return child

        def give_payload(child,body):
            child.stdin.write(body)
            child.stdin.close()
            child.stdin=None

        # The staged script runs from the per-reservation directory in this test.
        for filename in ("ammissione.js","trasporto_scientifico.js"):
            (work/filename).write_bytes((HERE/filename).read_bytes())
        result=reason=detail=None
        group=SupervisorGroup(channels,seconds=10)
        app=ApplicationSupervisor(group=group,custody=prepared,registered_parent=registered,
            admission=admitted,read_live=authority.read)
        if mode=="wrongParent":
            app=ApplicationSupervisor(group=group,custody=prepared,registered_parent=custodian,
                admission=admitted,read_live=authority.read)
            try:
                with app:
                    raise AssertionError("Mismatched parent entered")
            except ValueError as exc:
                assert str(exc)=="ZTF_APP_R4_REGISTERED_PARENT"
            assert launches==0
            prepared.abandon_before_launch()
            return dict(case=mode,applicationStarted=False,foreignParentRefused=True)
        with app:
            assert group._results=={}
            if mode=="permitDenied":
                try:
                    app.start(lambda _:False,start_client)
                except ValueError as exc:
                    assert str(exc)=="ZTF_HANDOFF_PERMIT"
                else:
                    raise AssertionError("Unauthorized spawn")
                assert launches==0
                prepared.abandon_before_launch()
                return dict(case=mode,applicationStarted=False,permitDenied=True)
            app.start(lambda offered:offered==pins,start_client)
            actual=app.process
            assert actual is not None and actual.pid!=registered.pid
            if mode=="foreign":
                client=spawn(str(work/"avvio-native.js"),stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,text=True)
                give_payload(client,payload)
            else:
                client=actual
            try:
                result=app.finish_channels(6)
            except ValueError as exc:
                reason=str(exc)
                detail=str(exc.__cause__)
            raw,error=client.communicate(timeout=6)
            if mode=="foreign":
                actual.stdin.close()
                actual.wait(timeout=5)
            exit_proof=app.verify_exit()
            read_after_exit=authority.read() if mode!="revoked" else None
            assert exit_proof["pid"]==actual.pid and exit_proof["exitCode"]==0 and launches==1
            assert mode=="revoked" or read_after_exit==admitted
        prepared.release_after_exit(actual)

        assert not any(t.is_alive() for t in group._pipe_threads)
        assert not error and client.returncode==0,(mode,error,client.returncode)
        got=json.loads(raw)
        if mode=="ordinary":
            assert reason is None and result==dict(live=2,stage=dict(verified="STAGE_VERIFIED")),(result,reason,detail)
            assert got==dict(first=True,final=True,opened=2,evidence="STAGE_VERIFIED",error=None),got
        else:
            assert result is None and reason.startswith("ZTF_GROUP_CHANNEL_FAILED:"),(mode,reason,detail)
            if mode=="foreign":
                assert detail=="ZTF_GROUP_FOREIGN_PROCESS" and not got["first"],(mode,detail,got)
            elif mode=="missing":
                assert detail=="ZTF_R4_ORIGINAL_EXITED" and got["opened"]==1,(mode,detail,got)
            else:
                assert reason=="ZTF_GROUP_CHANNEL_FAILED:stage" and detail=="ZTF_R4_RELEASE_PRESENT" and not got["final"],(mode,detail,got)
            assert got["evidence"] is None,got
        return dict(case=mode,result=result,rejected=reason,cause=detail,client=got,threadsJoined=True,
                    r4ParentStillAdmitted=read_after_exit==admitted,distinctBoundPid=True,applicationExitVerified=True)


def idle_cleanup():
    channel=Channel("idle",PIPE_PREFIX+uuid4().hex,lambda *_:None)
    with SupervisorGroup([channel],seconds=20) as group:
        assert group._pipe_threads[0].is_alive()
    assert not group._pipe_threads[0].is_alive()
    return True


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="stage-group-",dir=HERE) as name:
        cases=[run(mode,Path(name)/mode) for mode in ("ordinary","missing","revoked","foreign","permitDenied","wrongParent")]
    print(json.dumps(dict(host=os.environ["COMPUTERNAME"],cases=cases,preLaunchCancellation=idle_cleanup(),
        realWindowsPipes=True,actualProcessHandles=True,isolatedRegistry=True,canonicalRegistryWritten=False,
        pixInsightStarted=False,admissionRequested=False),indent=2))