"""Exercise a custodian-owned resume in an isolated Windows R18 fixture."""
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import tempfile

R18 = Path("O:/BKL046-API-probe-R4-Custodia-Avvio-R18-20261208/collauda.py")
PREVIOUS = Path("O:/BKL046-API-probe-R4-Custodia-Figlio-R18-20261208/collauda.py")
SUSPENDED = Path("O:/BKL046-API-probe-R4-Creazione-Sospesa-R18-20261208/collauda.py")
PINS = {
    R18: "adf44510388551c55a63bcaae8a9995ff703f365cd429a9158a086a9af10a76a",
    PREVIOUS: "e3d9c4f668bbb6c513d32cc50078341791a772106925a01e9c8802e29391e9f6",
    SUSPENDED: "db9703f3626fea3728e5caf5a18e483b71b8ed2d3b95426ae3db0e8304fe393d",
}

GUARDIAN_EXTENSION = """
    import ctypes
    from ctypes import wintypes as w
    api=LaunchHandles()
    dll=ctypes.WinDLL("kernel32",use_last_error=True)
    thread_pid=api.bind(dll.GetProcessIdOfThread,[w.HANDLE],w.DWORD)
    thread_id=api.bind(dll.GetThreadId,[w.HANDLE],w.DWORD)
    resume=api.bind(dll.ResumeThread,[w.HANDLE],w.DWORD)
    bind=line()
    must_match=bind["pin"]
    handoff=bind["handoff"]
    thread=int(handoff["threadHandle"])
    process=int(handoff["processHandle"])
    try:
        assert thread and process and thread!=process
        api.require_private(thread)
        api.require_private(process)
        pid,birth=api.process_identity(process)
        ok=(pid==must_match["pid"] and birth==must_match["birth"] and
            thread_pid(thread)==pid and thread_id(thread)==must_match["tid"] and
            list(api.lock_identity(lease.handle))==must_match["lock"] and
            lease.record["reservation"]==must_match["reservation"] and api.alive(process))
        emit(dict(accepted=ok))
        if ok:
            request=line()
            if request=={"resume":must_match["reservation"]}:
                emit(dict(checkpoint="request-verified"))
                commit=line()
                if commit=={"commit":True}:
                    assert lease.handle is not None and api.alive(process)
                    assert resume(thread)==1
                    emit(dict(resumedByCustodian=True,resumeCalls=1))
                    assert line()==request
                    emit(dict(replayRejected=True,resumeCalls=1))
                    assert line()=={"exit":True}
                else:
                    assert commit=={"exit":True}
            else:
                assert request=={"exit":True}
        else:
            assert line()=={"exit":True}
    finally:
        api.close_handle(thread)
        api.close_handle(process)
"""

PARENT = """
import _winapi
import ctypes
from ctypes import wintypes as w
import os
import subprocess

folder, boot, base, expected, witness = args
api=LaunchHandles()
pid,birth=api.process_identity(api.current())
emit(dict(pid=pid,creationFiletime=birth))
arm=line()
scope={**arm["scope"],"lock":tuple(arm["scope"]["lock"]),"guardian":tuple(arm["scope"]["guardian"])}
custody=OriginalLaunchCustody(arm["packet"],**scope)
assert line()=={"create":True}

def create():
    handle=custody.lock[0]
    startup=subprocess.STARTUPINFO(lpAttributeList={"handle_list":[handle]})
    command=subprocess.list2cmdline([sys.executable,"-I","-B","-S","-c",boot+witness,
                                      base,expected,folder,str(handle),"explicit"])
    os.set_handle_inheritable(handle,True)
    try:
        return _winapi.CreateProcess(sys.executable,command,None,None,True,
                                      0x4|subprocess.CREATE_NO_WINDOW,None,None,startup)
    finally:
        os.set_handle_inheritable(handle,False)
        api.require_private(handle)

child=None
thread=None
try:
    child=custody.spawn_once(create)
    process,thread,child_pid,tid=child
    emit(dict(pid=child_pid,birth=api.process_identity(process)[1],tid=tid))
    assert line()=={"transfer":True}
    guardian=api.open_process(0x101040,False,scope["guardian"][0])
    if not guardian:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        assert api.process_identity(guardian)==scope["guardian"] and api.alive(guardian)
        remote_process=api.duplicate_into(process,guardian,0x101000)
        remote_thread=w.HANDLE()
        old=thread
        thread=None
        ok=api.duplicate(api.current(),old,guardian,ctypes.byref(remote_thread),0x0802,False,1)
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())
        flags=w.DWORD()
        ctypes.set_last_error(0)
        assert not api.get_flags(old,ctypes.byref(flags)) and ctypes.get_last_error()==6
        emit(dict(processHandle=str(remote_process),threadHandle=str(remote_thread.value),sourceClosed=True))
    finally:
        api.close_handle(guardian)
    assert line()=={"exit":True}
finally:
    if thread is not None:
        _winapi.CloseHandle(thread)
    if child is not None:
        _winapi.CloseHandle(child[0])
"""


def require(value, detail):
    if not value:
        raise AssertionError(detail)


def digest_state(state):
    return {path.name: sha256(path.read_bytes()).hexdigest() for path in state.glob("*.json")}


def guardian_code(base):
    needle = '    assert line()=={"exit":True}\n'
    template = base["GUARDIAN"]
    require(template.count(needle) == 1, "Guardian insertion point")
    return template.replace(needle, GUARDIAN_EXTENSION)


def exercise(base, previous, suspended, api, scratch, mode):
    state = scratch / "state"
    state.mkdir()
    lock = state / "host.lock"
    lock.touch(exist_ok=False)
    identity = base["lock_identity"](api, lock)
    job = suspended["FixtureJob"](api)
    guardian = None
    parent = None
    child = None
    try:
        guardian = base["Actor"](guardian_code(base), str(base["CANDIDATE"]),
                                 base["CANDIDATE_SHA"], str(state), mode)
        ready = guardian.receive()
        require(ready["ready"], "Guardian readiness")
        g = api.open_process(0x1000, False, guardian.process.pid)
        if not g:
            raise ct.WinError(ct.get_last_error())
        try:
            guardian_pin = api.process_identity(g)
        finally:
            api.close_handle(g)
        parent = base["Actor"](PARENT, str(scratch), base["ACTOR_BOOT"],
                               str(base["ROOT"]), json.dumps(base["EXPECTED"]), previous["WITNESS"])
        job.add_actor(parent.process.pid)
        guardian.send(parent.receive())
        packet = guardian.receive()
        parent.send(dict(packet=packet, scope=dict(operation=mode, reservation=ready["reservation"],
                                                    guardian=guardian_pin, lock=identity)))
        before = digest_state(state)
        require(len(before) == 3 and "active.json" in before, "Expected retained records")
        parent.send({"create": True})
        staged = parent.receive()
        child = api.open_process(0x101000, False, staged["pid"])
        if not child:
            raise ct.WinError(ct.get_last_error())
        require(api.process_identity(child) == (staged["pid"], staged["birth"]), "Witness identity")
        job.verify_member(child)
        require(api.alive(child) and not (scratch / "witness.json").exists(), "Initially suspended")
        parent.send({"transfer": True})
        handoff = parent.receive()
        require(handoff["sourceClosed"] is True, "Source thread handle must be closed")
        pin = dict(staged, reservation=ready["reservation"], lock=list(identity))
        if mode == "wrong-thread":
            pin["tid"] += 1
        guardian.send(dict(pin=pin, handoff=handoff))
        accepted = mode != "wrong-thread"
        require(guardian.receive() == {"accepted": accepted}, "Thread binding result")
        resumed = mode == "nominal"
        if mode in {"nominal", "exit-after-request"}:
            request = {"resume": ready["reservation"]}
            guardian.send(request)
            require(guardian.receive() == {"checkpoint": "request-verified"}, "Resume request verified")
            if resumed:
                guardian.send({"commit": True})
                require(guardian.receive() == {"resumedByCustodian": True, "resumeCalls": 1}, "Custodian resume")
                witness = previous["await_witness"](scratch / "witness.json")
                require((witness["pid"], witness["birth"], witness["lock"]) ==
                        (staged["pid"], staged["birth"], list(identity)), "Inherited witness lock")
                guardian.send(request)
                require(guardian.receive() == {"replayRejected": True, "resumeCalls": 1}, "Resume replay")
        guardian.shutdown()
        parent.shutdown()
        require(api.alive(child), "Test lost witness early")
        base["expect_busy"](api, lock)
        if resumed:
            (scratch / "finish").touch(exist_ok=False)
        else:
            require(not (scratch / "witness.json").exists(), "Unexpected execution")
            job.close()
        require(api.wait(child, 10000) == 0, "Witness exit")
        require((scratch / "witness.json").exists() == resumed, "Final witness marker")
        base["assert_free"](api, lock, identity)
        require(digest_state(state) == before and not list(state.glob("*-released.json")), "Registry changed")
        return dict(case=mode, parentCreationHandleClosed=True, threadPinAccepted=accepted,
                    custodianResumeCalls=int(resumed), witnessRan=resumed,
                    consumedResumeReplayRejected=resumed, exclusiveWhileWitnessAlone=True,
                    reopenedSameLockAfterChildExit=True, retainedRecordsUnchanged=3)
    finally:
        (scratch / "finish").touch(exist_ok=True)
        job.close()
        if parent is not None:
            parent.cleanup()
        if guardian is not None:
            guardian.cleanup()
        if child:
            try:
                require(api.wait(child, 10000) == 0, "Witness cleanup")
            finally:
                api.close_handle(child)


def main():
    require(os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED", "Wrong host")
    for path, digest in PINS.items():
        require(sha256(path.read_bytes()).hexdigest() == digest, path.name)
    base, previous, suspended = (runpy.run_path(str(path)) for path in (R18, PREVIOUS, SUSPENDED))
    require(sha256(base["CANDIDATE"].read_bytes()).hexdigest() == base["CANDIDATE_SHA"], "R18 candidate")
    api = base["load_api"]()
    root = Path(__file__).resolve().parent
    records = []
    for mode in ("nominal", "exit-after-transfer", "exit-after-request", "wrong-thread"):
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=root) as folder:
            scratch = Path(folder).resolve()
            require(scratch.parent == root, "Scratch containment")
            records.append(exercise(base, previous, suspended, api, scratch, mode))
    print(json.dumps(dict(schema="BKL046_R18_CUSTODIAN_RESUMES_WITNESS_V1", cases=records,
                          canonicalRegistryAccesses=0, nativeAdmissionRequested=False,
                          pixInsightStarted=False, productionQualified=False),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
