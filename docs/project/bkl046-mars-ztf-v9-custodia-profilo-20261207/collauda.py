"""Exercise the local pipe against live process handles and an isolated NTFS R4 registry."""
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

HERE = Path(__file__).parent
sys.path.insert(0,str(HERE))
from ammissione import LiveAdmission
from fonte_r4 import OPERATION, ProcessWitness, ReadAuthority, identity, kernel
from pipe_locale import LocalPipe
from custodia_profilo import ProfileCustody

NODE = sys.argv[1]


def creation(handle):
    values = [w.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(int(handle),*(ct.byref(it) for it in values)):
        raise ct.WinError(ct.get_last_error())
    return (values[0].dwHighDateTime<<32)|values[0].dwLowDateTime


def pin(data):
    return sha256(data).hexdigest()


def terminate(process):
    if process.poll() is None:
        process.terminate()
    process.wait(timeout=5)


def run(mode, root):
    root.mkdir()
    reservation = str(uuid4())
    nonce = uuid4().hex
    session = w.DWORD()
    if not kernel.ProcessIdToSessionId(os.getpid(),ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    scope=dict(operation=OPERATION,request="testimone-live",reservation=reservation,
        session=session.value,subjectSha256="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9")

    with ExitStack() as stack:
        def spawn(*args,**kwargs):
            proc=subprocess.Popen([NODE,*args],**kwargs)
            stack.callback(terminate,proc)
            return proc

        guardian=spawn("-e","setTimeout(()=>{},25000)")
        client=spawn(str(HERE/"testimone.cjs"),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        bound=spawn("-e","setTimeout(()=>{},25000)") if mode=="foreignPeer" else client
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
            record_pins={name:pin(raw) for name,raw in records.items()})
        admitted=authority.read()
        directory=root/"Pleiades"
        directory.mkdir()
        (directory/"core-001-pxi.settings").write_bytes(b"fixture")
        profile=ProfileCustody(directory,scope,221)
        try:
            occupied=directory/"filters-221-pxi.xspd"
            occupied.write_bytes(b"collision")
            try:
                profile.assert_before_launch()
            except ValueError as exc:
                assert str(exc)=="ZTF_PROFILE_SLOT_OCCUPIED"
            else:
                raise AssertionError("occupied slot accepted")
        finally:
            occupied.unlink()
        profile.assert_before_launch()
        pulse=LiveAdmission(scope=scope,admission=admitted,nonce=nonce,endpoints=(),seconds=10,profile=profile)
        listener=stack.enter_context(LocalPipe(pulse.endpoint))
        listener.begin_accept()
        client.stdin.write(json.dumps(dict(mode=mode,scope=scope,nonce=nonce,pin=pulse.launch_pin(),profileDirectory=directory.as_posix())))
        client.stdin.close()
        client.stdin=None
        listener.accept(5)
        calls=0

        def read_live():
            nonlocal calls
            calls+=1
            if calls==2:
                if mode=="alteredDefault":
                    (directory/"core-001-pxi.settings").write_bytes(b"changed")
                if mode=="hardlink":
                    os.link(directory/"core-001-pxi.settings", directory/"filters-221-pxi.xspd")
                if mode=="release":
                    (root/f"{reservation}-released.json").write_bytes(b"fixture")
                if mode=="changedActive":
                    (root/"active.json").write_bytes(active+b" ")
                if mode=="guardianExited":
                    terminate(guardian)
                if mode=="replacedRecord":
                    target=root/f"{reservation}-original.json"
                    saved=target.with_suffix(".previous")
                    target.rename(saved)
                    target.write_bytes(recorded)
            return authority.read()

        count=reason=None
        try:
            count=pulse.serve(listener,original=original,read_live=read_live)
        except (ValueError,OSError) as exc:
            reason=str(exc)
        listener.close()
        raw,error=client.communicate(timeout=6)
        assert not error and client.returncode==0,(mode,error,client.returncode)
        got=json.loads(raw)
        assert got["foreignScope"] is False and got["connections"]==1,got
        rejected={"release":"ZTF_R4_RELEASE_PRESENT","changedActive":"ZTF_R4_RECORD_PIN",
            "guardianExited":"ZTF_R4_ORIGINAL_EXITED","foreignPeer":"ZTF_LIVE_R4_PEER",
            "replayedFrame":"ZTF_LIVE_R4_REQUEST","replacedRecord":"ZTF_R4_REGISTRY_RECORD_DRIFT"}
        rejected.update(wrongSlot="ZTF_LIVE_R4_PROFILE_REQUEST",
            alteredDefault="ZTF_PROFILE_DEFAULT_DRIFT",hardlink="ZTF_PROFILE_FILE_IDENTITY")
        if mode=="ordinary":
            assert reason is None and count==2 and got["checks"]==[True,True,False] and calls==4,(reason,got,calls)
        else:
            assert reason==rejected[mode] and count is None and not any(got["checks"][1:]),(mode,reason,got)
            assert got["checks"][0] is (mode!="foreignPeer"),(mode,got)
        return dict(case=mode,serverRefused=reason,checks=got["checks"],completedChecks=count,
            exactRegistryReads=calls)


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="live-r4-",dir=HERE) as name:
        modes=("ordinary","release","changedActive","guardianExited","foreignPeer","replayedFrame","replacedRecord","wrongSlot","alteredDefault","hardlink")
        cases=[run(mode,Path(name)/mode) for mode in modes]
    print(json.dumps(dict(host=os.environ["COMPUTERNAME"],cases=cases,realWindowsPipe=True,
        realProcessHandles=True,isolatedRegistry=True,canonicalRegistryWritten=False,
        admissionRequested=False,pixInsightStarted=False),indent=2))