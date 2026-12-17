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
from conferma import PIPE_PREFIX
from orion_supervisore import OrionSupervisor
from fonte_r4 import OPERATION, ProcessWitness, ReadAuthority, identity, kernel
from supervisori import Channel, SupervisorGroup

NODE=sys.argv[1]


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
        client=spawn(str(HERE/"testimone.cjs"),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        bound=spawn("-e","setTimeout(()=>{},25000)") if mode=="foreign" else client
        original=ProcessWitness(bound.pid,creation(bound._handle),session.value)
        stack.callback(original.close)
        custodian=ProcessWitness(guardian.pid,creation(guardian._handle),session.value)
        stack.callback(custodian.close)
        active=json.dumps(dict(protocol="DSG_PI_SERIAL_V1",milestone="BKL-046",operation=OPERATION,
            reservation=reservation,coordinatorPid=guardian.pid)).encode("ascii")
        recorded=json.dumps(dict(pid=bound.pid,creationFiletime=original.creation,
            callerPid=os.getpid())).encode("ascii")
        records=dict(zip(("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json"),
            (active,active,recorded),strict=True))
        for name,value in records.items():
            (root/name).write_bytes(value)
        authority=ReadAuthority(root,directory_id=identity(root,directory=True),reservation=reservation,
            original=original,guardian=custodian,caller_pid=os.getpid(),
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
        result=reason=detail=None
        with SupervisorGroup(channels,seconds=10) as group:
            assert group._results=={}
            group.bind_original(original=original,read_live=authority.read,admission=admitted)
            client.stdin.write(json.dumps(dict(mode=mode,scope=scope,nonce=nonce,pin=pulse.launch_pin(),
                stage=service.launch_pin(),slot=slot)))
            client.stdin.close()
            client.stdin=None
            try:
                result=group.finish(6)
            except ValueError as exc:
                reason=str(exc)
                detail=str(exc.__cause__)
            raw,error=client.communicate(timeout=6)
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
        return dict(case=mode,result=result,rejected=reason,cause=detail,client=got,threadsJoined=True)


def idle_cleanup():
    channel=Channel("idle",PIPE_PREFIX+uuid4().hex,lambda *_:None)
    with SupervisorGroup([channel],seconds=20) as group:
        assert group._pipe_threads[0].is_alive()
    assert not group._pipe_threads[0].is_alive()
    return True


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="stage-group-",dir=HERE) as name:
        cases=[run(mode,Path(name)/mode) for mode in ("ordinary","missing","revoked","foreign")]
    print(json.dumps(dict(host=os.environ["COMPUTERNAME"],cases=cases,preLaunchCancellation=idle_cleanup(),
        realWindowsPipes=True,actualProcessHandles=True,isolatedRegistry=True,canonicalRegistryWritten=False,
        pixInsightStarted=False,admissionRequested=False),indent=2))