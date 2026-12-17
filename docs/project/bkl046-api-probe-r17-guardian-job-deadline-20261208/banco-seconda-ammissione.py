"""Check actual second admission under a retained NTFS lease and record."""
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
CANDIDATE = ROOT / "fonti" / "coordinator.py"
EXPECTED = {
    "release_custody.py": "4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd",
    "launch_custody.py": "4296c52a0da322f193545e116a7d5fa6e43f0ccca58f1eb25b643fb452583a27",
}
CANDIDATE_SHA = "d8ebb704adc6bcfe72adfcc856b8a12231abd24bbb8de81e67c815a6fe3776df"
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


SERVE = """
file, digest, folder, milestone, operation, scenario = args
state = Path(folder).resolve(strict=True)
assert state.name == "state" and state.parent.name.startswith("DSG-custody-") and state.drive == "O:"
raw = Path(file).read_bytes()
assert sha256(raw).hexdigest() == digest
ns = {"__name__": "reviewed_r18_r2_fixture"}
exec(compile(raw, file, "exec"), ns)
scans = 0

def counted_scan():
    global scans
    scans += 1
    return ns["scan_pixinsight"]()

try:
    raise SystemExit(ns["serve"](milestone, operation, state, counted_scan,
                                 share_launch_custody=scenario == "original"))
except (RuntimeError, OSError) as exc:
    if scenario == "original":
        raise
    emit(dict(error=str(exc), errno=getattr(exc, "errno", None), scannerCalls=scans))
"""


MILESTONES = ("BKL-046", "BKL-049", "BKL-051")


def serve(state, milestone, operation, mode="contender"):
    return Actor(SERVE, str(CANDIDATE), CANDIDATE_SHA, str(state), milestone, operation, mode)


def rejects(state, errno):
    expected = "HOST_BUSY_OR_LOCK_UNAVAILABLE" if errno else "UNRESOLVED_PREVIOUS_RESERVATION_NO_AUTOMATIC_RECOVERY"
    results = {}
    for milestone in MILESTONES:
        actor = serve(state, milestone, "second-" + milestone)
        try:
            row = actor.receive()
            require(expected in row["error"] and row["errno"] == errno and row["scannerCalls"] == 0,
                    (milestone, row))
            require(actor.process.wait(timeout=5) == 0, "assertion wrapper did not exit")
            results[milestone] = expected
        finally:
            actor.cleanup()
    return results


def controls(root):
    results = {}
    for milestone in MILESTONES:
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=root) as folder:
            state = Path(folder) / "state"
            state.mkdir()
            actor = serve(state, milestone, "clean-control-" + milestone)
            try:
                ready = actor.receive()
                active = json.loads((state / "active.json").read_bytes())
                require(ready["status"] == "LEASE_READY" and active["reservation"] == ready["reservation"] and
                        active["milestone"] == milestone and active["operation"] == "clean-control-" + milestone,
                        "clean control did not acquire")
                results[milestone] = "LEASE_READY"
            finally:
                actor.cleanup()
    return results


def exercise(api, scratch):
    state = scratch / "state"
    state.mkdir()
    lock_path = state / "host.lock"
    lock_path.touch(exist_ok=False)
    lock = lock_identity(api, lock_path)
    operation = "1" * 32
    guardian = serve(state, "BKL-051", operation, "original")
    parent = None
    hold = {}
    try:
        ready = guardian.receive()
        require(ready["status"] == "LEASE_READY" and tuple(ready["lock"]) == lock, "original lease not live")
        parent = Actor(PARENT)
        identity = parent.receive()
        guardian.send({"command":"BIND_ORIGINAL", "pid":identity["pid"],
                       "creationFiletime":str(identity["creationFiletime"])})
        bound = guardian.receive()
        require(bound["status"] == "ORIGINAL_BOUND", "original parent not bound")
        reservation = ready["reservation"]
        names = ("active.json", reservation + "-acquired.json", reservation + "-original.json")
        records = {name: (state / name).read_bytes() for name in names}
        parent.send({"packet": bound["launchCustody"], "scope": dict(operation=operation,
                    reservation=reservation, guardian=ready["guardian"], lock=lock)})
        require(parent.receive() == {"armed": True}, "handoff mismatch")
        parent.send({"start": True})
        require(parent.receive() == {"passedLastLiveCheck": True}, "boundary not reached")
        guardian.process.kill()
        guardian.process.wait(timeout=5)
        hold["custodianGoneBeforeChild"] = rejects(state, 32)
        parent.send({"resume": True})
        witness = parent.receive()
        require(witness["reason"] == "R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED"
                and witness["retained"] and witness["calls"] == 1, "post-capture hold")
        child = api.open_process(0x1000 | 0x100000, False, witness["child"][0])
        if not child:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            require(list(api.process_identity(child)) == witness["child"] and api.alive(child), "original child")
            hold["originalChildLive"] = rejects(state, 32)
            require(api.alive(child), "witness left during attempts")
            parent.send({"stopWitness": True})
            require(parent.receive() == {"childExit": 0, "sameHandle": True} and not api.alive(child),
                    "original exit not verified")
        finally:
            api.close_handle(child)
        hold["childExitedParentLive"] = rejects(state, 32)
        parent.shutdown()
        assert_free(api, lock_path, lock)
        hold["parentExitedActiveRetained"] = rejects(state, None)
        require(all((state / name).read_bytes() == raw for name, raw in records.items())
                and not list(state.glob("*-released.json")) and
                {name.name for name in state.iterdir()} == set(names) | {"host.lock"}, "state changed")
        return {"stages":hold, "retainedOriginalRecords":len(records), "releaseReceiptAbsent": True}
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
    control = controls(scratch)
    with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=scratch) as folder:
        result = exercise(api, Path(folder))
    with out.open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema":"BKL046_API_PROBE_R4_SECOND_ADMISSION_R18_R2_V1", "controls": control,
                   "loss": result, "coordinatorSha256": CANDIDATE_SHA, "canonicalRegistryAccesses": 0,
                   "nativeAdmissionRequested": False, "pixInsightStarted": False},
                  file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main()
