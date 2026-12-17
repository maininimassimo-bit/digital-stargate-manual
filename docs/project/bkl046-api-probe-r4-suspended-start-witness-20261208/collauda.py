"""Exercise suspended startup with the original Windows lease and a benign child."""
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parent
CANDIDATE = ROOT / "fonti" / "coordinator-candidate.py"
EXPECTED = {
    "release_custody.py": "4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd",
    "launch_custody.py": "4296c52a0da322f193545e116a7d5fa6e43f0ccca58f1eb25b643fb452583a27",
}
CANDIDATE_SHA = "5067971e0a9852ad5568f31cd16cdd1d1c0fa248a67e03dcd628c0cb205fc124"
ACTOR_BOOT = """
from hashlib import sha256
from pathlib import Path
import json,sys,types
root, manifest, *args = sys.argv[1:]
def module(name, expected):
    path = Path(root) / (name + ".py")
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected
    m = types.ModuleType("fixture." + name)
    sys.modules[m.__name__] = m
    exec(compile(raw, str(path), "exec"), m.__dict__)
    return m
for leaf,digest in json.loads(manifest).items():
    module(leaf.removesuffix(".py"),digest)
from fixture.launch_custody import LaunchHandles, OriginalLaunchCustody, transfer_launch_custody

def emit(value):
    print(json.dumps(value),flush=True)

def line():
    return json.loads(sys.stdin.buffer.readline())
"""
GUARDIAN = """
candidate,digest,folder,operation=args
state=Path(folder).resolve(strict=True)
assert state.name=="state" and state.parent.name.startswith("DSG-custody-")
raw=Path(candidate).read_bytes()
assert sha256(raw).hexdigest()==digest
ns={"__name__":"release_candidate"}
exec(compile(raw,candidate,"exec"),ns)
lease=ns["Lease"]("BKL-051",operation,state,lambda:[],checked_release=True).acquire()
try:
    emit(dict(ready=True,reservation=lease.record["reservation"]))
    exact=line()
    lease.write_record(lease.record["reservation"]+"-original.json",exact)
    emit(transfer_launch_custody(lease,exact))
    assert line()=={"exit":True}
finally:
    lease.close_handle()
"""
PARENT = """
import _winapi
from ctypes import wintypes
import ctypes
import subprocess
import time

api = LaunchHandles()
pid, birth = api.process_identity(api.current())
emit(dict(pid=pid, creationFiletime=birth))
arm = line()
scope = dict(arm["scope"], lock=tuple(arm["scope"]["lock"]), guardian=tuple(arm["scope"]["guardian"]))
custody = OriginalLaunchCustody(arm["packet"], **scope)
emit({"armed": True})
work = Path(args[0]).resolve(strict=True)
assert work.name.startswith("DSG-custody-") and work.drive == "O:"
assert line() == {"start": True}
calls = 0

def witness():
    global calls
    calls += 1
    code = "from pathlib import Path; import sys; Path(sys.argv[1]).open('x').close()"
    argv = [sys.executable, "-I", "-S", "-B", "-c", code, str(work / "witness-executed")]
    return _winapi.CreateProcess(sys.executable, subprocess.list2cmdline(argv), None, None, False,
                                 0x4, None, str(work), subprocess.STARTUPINFO())

created = custody.spawn_original_once(witness)
process, thread, child_pid, _ = created
try:
    child_id = api.process_identity(int(process))
    assert child_id[0] == child_pid and api.alive(int(process))
    assert not (work / "witness-executed").exists()
    emit({"suspendedChild": child_id})
    assert line() == {"authorizeResume": True}
    reason = None
    try:
        custody.verify_after_capture(created)
    except RuntimeError as exc:
        reason = str(exc)
    emit({"preResumeFailure": reason})
    assert line() == {"continue": True}
    if reason is None:
        resume = ctypes.WinDLL("kernel32", use_last_error=True).ResumeThread
        resume.argtypes = [wintypes.HANDLE]
        resume.restype = wintypes.DWORD
        assert resume(int(thread)) == 1
    else:
        _winapi.TerminateProcess(process, 123)
    assert _winapi.WaitForSingleObject(process, 5000) == 0
    assert api.process_identity(int(process)) == child_id

    post = None
    try:
        custody.verify_after_capture(created)
    except RuntimeError as exc:
        post = str(exc)
    retry = None
    try:
        custody.spawn_original_once(witness)
    except RuntimeError as exc:
        retry = str(exc)
    emit(dict(executed=(work / "witness-executed").is_file(), exitCode=_winapi.GetExitCodeProcess(process),
              verificationAfterExit=post, retry=retry, calls=calls, sameOriginal=custody.spawned is created))
    assert line() == {"exit": True}
finally:
    if api.alive(int(process)):
        _winapi.TerminateProcess(process, 123)
        _winapi.WaitForSingleObject(process, 5000)
    _winapi.CloseHandle(thread)
    _winapi.CloseHandle(process)
"""

def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


class Actor:
    def __init__(self, source, *args):
        self.process = subprocess.Popen([sys.executable,"-I","-B","-S","-c",ACTOR_BOOT + source,
                                        str(ROOT / "fonti"), json.dumps(EXPECTED), *args],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.messages = queue.Queue()

        def reader():
            for line in self.process.stdout:
                self.messages.put(line)
            self.messages.put(None)

        self.reader = threading.Thread(target=reader, daemon=True)
        self.reader.start()

    def send(self, value):
        raw = json.dumps(value).encode("ascii") + b"\n"
        require(self.process.stdin.write(raw) == len(raw), "Partial command")
        self.process.stdin.flush()

    def receive(self):
        message = self.messages.get(timeout=10)
        if message is None:
            raise RuntimeError(self.process.stderr.read().decode("utf-8", "replace"))
        return json.loads(message)

    def shutdown(self):
        self.send({"exit":True})
        require(self.process.wait(timeout=10) == 0, "Actor exit")

    def cleanup(self):
        if self.process.poll() is None:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        self.reader.join(timeout=3)
        for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
            stream.close()


def load_api():
    namespace = {"__name__":"fixture_controller"}
    argv = sys.argv
    try:
        sys.argv = [argv[0], str(ROOT / "fonti"), json.dumps(EXPECTED)]
        exec(compile(ACTOR_BOOT, "<fixture controller>", "exec"), namespace)
    finally:
        sys.argv = argv
    return namespace["LaunchHandles"]()


def lock_identity(api, path):
    with api.reader(path) as (handle, _):
        return api.lock_identity(handle)


def expect_busy(api, path):
    try:
        handle = api.open(path, 0xC0000000, 0, 0)
    except OSError as error:
        require(error.winerror == 32, f"Unexpected contention error {error}")
        return
    api.close_handle(handle)
    raise AssertionError("Exclusive lock was lost")


def assert_free(api, path, lock):
    handle = api.open(path, 0xC0000000, 0, 0)
    try:
        require(api.lock_identity(handle) == lock, "Lock file changed")
    finally:
        api.close_handle(handle)


def exercise(api, scratch, mode):
    state = scratch / "state"
    state.mkdir()
    lock_path = state / "host.lock"
    lock_path.touch(exist_ok=False)
    lock = lock_identity(api, lock_path)
    guardian = Actor(GUARDIAN, str(CANDIDATE), CANDIDATE_SHA, str(state), "fixture-suspended")
    parent = None
    expected_exit = "R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED"
    try:
        ready = guardian.receive()
        require(ready["ready"], "guardian not live")
        handle = api.open_process(0x1000, False, guardian.process.pid)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            guardian_pin = api.process_identity(handle)
        finally:
            api.close_handle(handle)
        parent = Actor(PARENT, str(scratch))
        guardian.send(parent.receive())
        packet = guardian.receive()
        reservation = ready["reservation"]
        names = ("active.json", reservation + "-acquired.json", reservation + "-original.json")
        records = {name: (state / name).read_bytes() for name in names}
        parent.send({"packet": packet, "scope": dict(operation="fixture-suspended", reservation=reservation,
                                                    guardian=guardian_pin, lock=lock)})
        require(parent.receive() == {"armed": True}, "handoff mismatch")
        parent.send({"start": True})
        identity = parent.receive()["suspendedChild"]
        require(not (scratch / "witness-executed").exists(), "child code before resume")
        check = api.open_process(0x1000 | 0x100000, False, identity[0])
        if not check:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            require(list(api.process_identity(check)) == identity and api.alive(check), "suspended original")
            expect_busy(api, lock_path)
            if mode == "beforeRecheck":
                guardian.shutdown()
                expect_busy(api, lock_path)
            parent.send({"authorizeResume": True})
            pre = parent.receive()["preResumeFailure"]
            require(pre == (expected_exit if mode == "beforeRecheck" else None), "recheck result")
            if mode == "afterRecheck":
                guardian.shutdown()
                expect_busy(api, lock_path)
            require(not (scratch / "witness-executed").exists(), "early child code")
            parent.send({"continue": True})
            outcome = parent.receive()
            require(outcome["sameOriginal"] and outcome["calls"] == 1 and
                    outcome["retry"] == "R4_LAUNCH_CUSTODY_START_CONSUMED", "consumption or retention")
            require(outcome["executed"] is (mode != "beforeRecheck") and
                    outcome["exitCode"] == (123 if mode == "beforeRecheck" else 0), "child code vs admission")
            require(outcome["verificationAfterExit"] == {
                "live": None, "beforeRecheck": "R4_LAUNCH_CUSTODY_ACTOR_OR_STICKY_FAILURE",
                "afterRecheck": expected_exit,
            }[mode], "post-resume custody")
            require(list(api.process_identity(check)) == identity and not api.alive(check), "original exit")
        finally:
            api.close_handle(check)
        expect_busy(api, lock_path)
        parent.shutdown()
        if mode == "live":
            expect_busy(api, lock_path)
            guardian.shutdown()
        assert_free(api, lock_path, lock)
        require(all((state / name).read_bytes() == raw for name, raw in records.items())
                and not list(state.glob("*-released.json")), "retained records")
        return {"suspendedProcessCreated": True, "childCodeExecuted": outcome["executed"],
                "preResumeFailure": pre, "postExitFailure": outcome["verificationAfterExit"],
                "originalExitCode": outcome["exitCode"], "retryRefused": True,
                "sameOriginalHandle": True, "lockPreservedAtChecks": True, "recordsPreserved": len(records)}
    finally:
        if parent is not None:
            parent.cleanup()
        guardian.cleanup()


def main():
    require(os.environ.get("COMPUTERNAME", "").casefold() == "dsg-shared", "wrong host")
    api = load_api()
    out, scratch = map(Path, sys.argv[1:])
    scratch = scratch.resolve(strict=True)
    require(not out.exists() and scratch.drive == "O:" and scratch.is_dir(), "unexpected fixture paths")
    results = {}
    for mode in ("live", "beforeRecheck", "afterRecheck"):
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=scratch) as folder:
            results[mode] = exercise(api, Path(folder), mode)
    with out.open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema": "BKL046_API_PROBE_R4_SUSPENDED_START_WITNESS_V1",
                   "cases": results, "nativeAdmissionRequested": False, "pixInsightStarted": False,
                   "canonicalRegistryAccesses": 0, "dropInForPopenContract": False}, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()
