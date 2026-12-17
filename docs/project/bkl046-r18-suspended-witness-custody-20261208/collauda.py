"""Exercise a suspended Windows witness without granting scientific admission."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import tempfile

R18 = Path("O:/BKL046-API-probe-R4-Custodia-Avvio-R18-20261208/collauda.py")
PREVIOUS = Path("O:/BKL046-API-probe-R4-Custodia-Figlio-R18-20261208/collauda.py")
PINS = {
    R18: "adf44510388551c55a63bcaae8a9995ff703f365cd429a9158a086a9af10a76a",
    PREVIOUS: "e3d9c4f668bbb6c513d32cc50078341791a772106925a01e9c8802e29391e9f6",
}

PARENT = """
import _winapi
import ctypes
from ctypes import wintypes as w
import os
import subprocess

folder, mode, boot, base, expected, witness = args
api=LaunchHandles()
pid,birth=api.process_identity(api.current())
emit(dict(pid=pid,creationFiletime=birth))
arm=line()
scope={**arm["scope"],"lock":tuple(arm["scope"]["lock"]),"guardian":tuple(arm["scope"]["guardian"])}
custody=OriginalLaunchCustody(arm["packet"],**scope)
emit(dict(armed=True))
assert line()=={"start":True}
calls=0
resume_calls=0
child=None

def create_witness():
    global calls
    calls+=1
    emit(dict(checkpoint="before-create"))
    assert line()=={"continue":True}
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

try:
    try:
        child=custody.spawn_once(create_witness)
        stage="await-resume"
    except RuntimeError as err:
        assert str(err)=="R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED"
        child=custody.spawned
        stage="post-create-refused"
    assert child is not None
    process,thread,child_pid,_=child
    emit(dict(checkpoint=stage,pid=child_pid,birth=api.process_identity(process)[1]))
    assert line()=={"continue":True}
    if mode=="parent-loss":
        os._exit(37)
    if stage=="await-resume":
        try:
            custody.require_live()
        except RuntimeError as err:
            assert str(err)=="R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED"
            stage="pre-resume-refused"
        else:
            dll=ctypes.WinDLL("kernel32",use_last_error=True)
            resume=api.bind(dll.ResumeThread,[w.HANDLE],w.DWORD)
            resume_calls+=1
            assert resume(thread)==1
            stage="resumed"
    if stage!="resumed":
        assert _winapi.WaitForSingleObject(process,0)==258
        _winapi.TerminateProcess(process,38)
        assert _winapi.WaitForSingleObject(process,10000)==0
    try:
        custody.spawn_once(create_witness)
        raise AssertionError("Unexpected retry")
    except RuntimeError as err:
        assert str(err)=="R4_LAUNCH_CUSTODY_START_CONSUMED"
    emit(dict(checkpoint=stage,createCalls=calls,resumeCalls=resume_calls,retryRejected=True))
    assert line()=={"exit":True}
finally:
    if child is not None:
        _winapi.CloseHandle(child[1])
        _winapi.CloseHandle(child[0])
"""


class BasicLimit(ct.Structure):
    _fields_ = [
        ("processTime", ct.c_longlong), ("jobTime", ct.c_longlong), ("flags", w.DWORD),
        ("minimumWorkingSet", ct.c_size_t), ("maximumWorkingSet", ct.c_size_t),
        ("activeProcesses", w.DWORD), ("affinity", ct.c_size_t),
        ("priority", w.DWORD), ("scheduling", w.DWORD),
    ]


class ExtendedLimit(ct.Structure):
    _fields_ = [
        ("basic", BasicLimit), ("ioCounters", ct.c_ulonglong * 6),
        ("processMemory", ct.c_size_t), ("jobMemory", ct.c_size_t),
        ("peakProcessMemory", ct.c_size_t), ("peakJobMemory", ct.c_size_t),
    ]


class FixtureJob:
    def __init__(self, api):
        self.api = api
        dll = ct.WinDLL("kernel32", use_last_error=True)
        self.create = api.bind(dll.CreateJobObjectW, [ct.c_void_p, w.LPCWSTR], w.HANDLE)
        self.set_info = api.bind(dll.SetInformationJobObject,
                                 [w.HANDLE, ct.c_int, ct.c_void_p, w.DWORD], w.BOOL)
        self.assign = api.bind(dll.AssignProcessToJobObject, [w.HANDLE, w.HANDLE], w.BOOL)
        self.is_in = api.bind(dll.IsProcessInJob, [w.HANDLE, w.HANDLE, ct.POINTER(w.BOOL)], w.BOOL)
        self.handle = self.create(None, None)
        if not self.handle:
            raise ct.WinError(ct.get_last_error())
        limit = ExtendedLimit()
        limit.basic.flags = 0x2000
        if not self.set_info(self.handle, 9, ct.byref(limit), ct.sizeof(limit)):
            error = ct.WinError(ct.get_last_error())
            self.close()
            raise error

    def add_actor(self, pid):
        process = self.api.open_process(0x00100101, False, pid)
        if not process:
            raise ct.WinError(ct.get_last_error())
        try:
            if not self.assign(self.handle, process):
                raise ct.WinError(ct.get_last_error())
        finally:
            self.api.close_handle(process)

    def verify_member(self, process):
        member = w.BOOL()
        if not self.is_in(process, self.handle, ct.byref(member)):
            raise ct.WinError(ct.get_last_error())
        require(member.value, "Witness escaped fixture job")

    def close(self):
        if self.handle:
            handle, self.handle = self.handle, None
            if not self.api.close_handle(handle):
                raise ct.WinError(ct.get_last_error())


def require(value, detail):
    if not value:
        raise AssertionError(detail)


def digest_state(state):
    return {path.name: sha256(path.read_bytes()).hexdigest() for path in state.glob("*.json")}


def prepare(base, previous, api, job, guardian, scratch, lock, mode):
    ready = guardian.receive()
    require(ready["ready"], "Guardian not live")
    handle = api.open_process(0x1000, False, guardian.process.pid)
    if not handle:
        raise ct.WinError(ct.get_last_error())
    try:
        guardian_pin = api.process_identity(handle)
    finally:
        api.close_handle(handle)
    parent = base["Actor"](PARENT, str(scratch), mode, base["ACTOR_BOOT"],
                           str(base["ROOT"]), json.dumps(base["EXPECTED"]), previous["WITNESS"])
    try:
        job.add_actor(parent.process.pid)
        guardian.send(parent.receive())
        packet = guardian.receive()
        parent.send(dict(packet=packet, scope=dict(operation=mode, reservation=ready["reservation"],
                                                    guardian=guardian_pin, lock=lock)))
        require(parent.receive() == {"armed": True}, "Handoff failed")
        return parent
    except BaseException:
        parent.cleanup()
        raise


def exercise(base, previous, api, scratch, mode):
    state = scratch / "state"
    state.mkdir()
    lock_path = state / "host.lock"
    lock_path.touch(exist_ok=False)
    identity = base["lock_identity"](api, lock_path)
    job = FixtureJob(api)
    guardian = None
    parent = None
    witness_handle = None
    try:
        guardian = base["Actor"](base["GUARDIAN"], str(base["CANDIDATE"]), base["CANDIDATE_SHA"], str(state), mode)
        parent = prepare(base, previous, api, job, guardian, scratch, identity, mode)
        before = digest_state(state)
        require(len(before) == 3 and "active.json" in before, "Expected retained records")
        base["expect_busy"](api, lock_path)
        parent.send({"start": True})
        require(parent.receive() == {"checkpoint": "before-create"}, "Creation checkpoint")
        if mode == "before-create":
            guardian.shutdown()
        parent.send({"continue": True})
        stage = parent.receive()
        wanted = "post-create-refused" if mode == "before-create" else "await-resume"
        require(stage["checkpoint"] == wanted, "Post-creation check")
        witness_handle = api.open_process(0x101000, False, stage["pid"])
        if not witness_handle:
            raise ct.WinError(ct.get_last_error())
        require(api.process_identity(witness_handle) == (stage["pid"], stage["birth"]), "Witness identity")
        job.verify_member(witness_handle)
        require(api.alive(witness_handle) and not (scratch / "witness.json").exists(), "Suspended initially")
        base["expect_busy"](api, lock_path)
        if mode in {"before-resume", "parent-loss"}:
            guardian.shutdown()
        parent.send({"continue": True})
        resumed = mode == "nominal"
        if mode == "parent-loss":
            require(parent.process.wait(timeout=10) == 37, "Expected isolated parent loss")
            require(api.alive(witness_handle), "Witness cannot depend on a late job assignment")
            base["expect_busy"](api, lock_path)
            job.close()
            require(api.wait(witness_handle, 10000) == 0, "Kill-on-close completed")
            require(not (scratch / "witness.json").exists(), "Unexpected suspended witness code")
        else:
            after = parent.receive()
            expected_stage = {"nominal": "resumed", "before-create": "post-create-refused",
                              "before-resume": "pre-resume-refused"}[mode]
            require(after == dict(checkpoint=expected_stage, createCalls=1, resumeCalls=int(resumed),
                                  retryRejected=True), "Stage outcome")
            if resumed:
                witness = previous["await_witness"](scratch / "witness.json")
                require((witness["pid"], witness["birth"], witness["lock"]) ==
                        (stage["pid"], stage["birth"], list(identity)), "Inherited witness lock")
                (scratch / "finish").touch(exist_ok=False)
                guardian.shutdown()
            require(api.wait(witness_handle, 10000) == 0, "Witness did not exit")
            if not resumed:
                require(not (scratch / "witness.json").exists(), "Unexpected witness code")
            base["expect_busy"](api, lock_path)
            parent.shutdown()
        base["assert_free"](api, lock_path, identity)
        require(digest_state(state) == before and not list(state.glob("*-released.json")), "Registry changed")
        return dict(case=mode, createdSuspended=True, witnessJobMembershipVerified=True,
                    witnessRan=resumed, reopenedSameLockAfterAllHoldersExited=True,
                    threeRetainedRecordsUnchanged=True, ordinaryReleaseReceipt=False,
                    fixtureJobClosedToRecover=mode == "parent-loss")
    finally:
        (scratch / "finish").touch(exist_ok=True)
        job.close()
        if parent is not None:
            parent.cleanup()
        if guardian is not None:
            guardian.cleanup()
        if witness_handle:
            try:
                require(api.wait(witness_handle, 10000) == 0, "Witness cleanup")
            finally:
                api.close_handle(witness_handle)


def main():
    require(os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED", "Wrong host")
    for path, digest in PINS.items():
        require(sha256(path.read_bytes()).hexdigest() == digest, path.name)
    base, previous = runpy.run_path(str(R18)), runpy.run_path(str(PREVIOUS))
    require(sha256(base["CANDIDATE"].read_bytes()).hexdigest() == base["CANDIDATE_SHA"], "R18 candidate")
    api = base["load_api"]()
    root = Path(__file__).resolve().parent
    records = []
    for mode in ("nominal", "before-create", "before-resume", "parent-loss"):
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=root) as folder:
            scratch = Path(folder).resolve()
            require(scratch.parent == root, "Scratch containment")
            records.append(exercise(base, previous, api, scratch, mode))
    print(json.dumps(dict(schema="BKL046_R18_SUSPENDED_WITNESS_CUSTODY_V1", cases=records,
                          witnessExecutable="fixture Python", canonicalRegistryAccesses=0,
                          nativeAdmissionRequested=False, pixInsightStarted=False,
                          productionQualified=False), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
