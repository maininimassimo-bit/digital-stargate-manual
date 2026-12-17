"""Exercise the after-check lease with one benign, real Windows process."""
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
import subprocess
api = LaunchHandles()
pid, birth = api.process_identity(api.current())
emit(dict(pid=pid, creationFiletime=birth))
arm = line()
scope = dict(arm["scope"], lock=tuple(arm["scope"]["lock"]), guardian=tuple(arm["scope"]["guardian"]))
custody = OriginalLaunchCustody(arm["packet"], **scope)
emit({"armed": True})
assert line() == {"start": True}
calls = 0

def witness():
    global calls
    calls += 1
    emit({"passedLastLiveCheck": True})
    assert line() == {"resume": True}
    return subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c",
        "import sys; print('WITNESS_READY',flush=True); sys.stdin.buffer.read()"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE)

process = custody.spawn_original_once(witness)
try:
    assert process.stdout.readline().rstrip(b"\\r\\n") == b"WITNESS_READY"
    child_id = api.process_identity(int(process._handle))
    assert child_id[0] == process.pid and process.poll() is None
    reason = None
    try:
        custody.verify_after_capture(process)
    except RuntimeError as exc:
        reason = str(exc)
    repeat = None
    try:
        custody.spawn_original_once(witness)
    except RuntimeError as exc:
        repeat = str(exc)
    emit(dict(child=child_id, verified=reason is None, reason=reason,
              retry=repeat, calls=calls, retained=custody.spawned is process))
    assert line() == {"stopWitness": True}
    process.stdin.close()
    assert process.wait(timeout=5) == 0
    assert api.process_identity(int(process._handle)) == child_id
    emit(dict(childExit=0, sameHandle=True))
    assert line() == {"exit": True}
finally:
    if process.poll() is None:
        process.stdin.close()
        process.wait(timeout=5)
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


def exercise(api, scratch, stop_guardian):
    state = scratch / "state"
    state.mkdir()
    lock_path = state / "host.lock"
    lock_path.touch(exist_ok=False)
    lock = lock_identity(api, lock_path)
    guardian = Actor(GUARDIAN, str(CANDIDATE), CANDIDATE_SHA, str(state), "fixture-after-check")
    parent = None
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
        parent = Actor(PARENT)
        guardian.send(parent.receive())
        packet = guardian.receive()
        reservation = ready["reservation"]
        names = ("active.json", reservation + "-acquired.json", reservation + "-original.json")
        records = {name: (state / name).read_bytes() for name in names}
        parent.send({"packet": packet, "scope": dict(operation="fixture-after-check", reservation=reservation,
                                                    guardian=guardian_pin, lock=lock)})
        require(parent.receive() == {"armed": True}, "handoff mismatch")
        expect_busy(api, lock_path)
        parent.send({"start": True})
        require(parent.receive() == {"passedLastLiveCheck": True}, "start boundary not reached")
        if stop_guardian:
            guardian.shutdown()
        expect_busy(api, lock_path)
        parent.send({"resume": True})
        outcome = parent.receive()
        require(outcome["verified"] is not stop_guardian and outcome["retained"] and outcome["calls"] == 1
                and outcome["retry"] == "R4_LAUNCH_CUSTODY_START_CONSUMED", "acknowledgment or retry")
        require(outcome["reason"] == ("R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED" if stop_guardian else None),
                "post-capture result")
        handle = api.open_process(0x1000 | 0x100000, False, outcome["child"][0])
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            require(list(api.process_identity(handle)) == outcome["child"] and api.alive(handle), "original witness")
            expect_busy(api, lock_path)
            parent.send({"stopWitness": True})
            require(parent.receive() == {"childExit": 0, "sameHandle": True} and not api.alive(handle),
                    "original witness exit")
        finally:
            api.close_handle(handle)
        expect_busy(api, lock_path)
        parent.shutdown()
        if not stop_guardian:
            expect_busy(api, lock_path)
            guardian.shutdown()
        assert_free(api, lock_path, lock)
        require(all((state / name).read_bytes() == raw for name, raw in records.items())
                and not list(state.glob("*-released.json")), "retained records")
        return {"guardianExitedBeforeCreateProcess": stop_guardian, "realChildStarted": True,
                "postCaptureAccepted": outcome["verified"], "exactFailure": outcome["reason"],
                "retryRefused": True, "childRetainedByOriginalHandle": True,
                "exclusiveLockWhileChildObservedLive": True, "exclusiveLockAfterChildExit": True,
                "recordsPreserved": len(records), "releaseReceiptAbsent": True}
    finally:
        if parent is not None:
            parent.cleanup()
        guardian.cleanup()


def main():
    require(os.environ.get("COMPUTERNAME", "").casefold() == "dsg-shared", "wrong host")
    api = load_api()
    out = sys.argv[1]
    require(not Path(out).exists(), "output exists")
    scratch_root = Path(sys.argv[2]).resolve(strict=True)
    require(scratch_root.drive == "O:", "require isolated local NTFS work volume")
    results = {}
    for mode, value in (("liveControl", False), ("custodianLostAfterCheck", True)):
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=scratch_root) as folder:
            results[mode] = exercise(api, Path(folder), value)
    with Path(out).open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema": "BKL046_API_PROBE_R4_POST_CHECK_PROCESS_WITNESS_V1",
                   "cases": results, "nativeAdmissionRequested": False, "pixInsightStarted": False,
                   "canonicalRegistryAccesses": 0}, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()
