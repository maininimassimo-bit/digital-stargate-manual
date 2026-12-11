"""Real Windows processes and file handles, with a marker callback in place of PixInsight."""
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

ROOT = Path("O:/BKL046-API-probe-R4-Custodia-Avvio-R18-20261208")
CANDIDATE = Path("O:/BKL046-API-probe-R4-Custodia-Rilascio-R18-20261208/coordinator-candidate.py")
EXPECTED = {
    "release_custody.py": "4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd",
    "launch_custody.py": "2df6b003dbb269a4f37ea062892c2e210447f23f7f35aef37a7613c9760583c4",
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
    m = types.ModuleType(name)
    sys.modules[name] = m
    exec(compile(raw, str(path), "exec"), m.__dict__)
    return m
for leaf,digest in json.loads(manifest).items():
    module(leaf.removesuffix(".py"),digest)
from launch_custody import LaunchHandles, OriginalLaunchCustody, transfer_launch_custody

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
api=LaunchHandles()
pid,birth=api.process_identity(api.current())
emit(dict(pid=pid,creationFiletime=birth))
arm=line()
scope={**arm["scope"],"lock":tuple(arm["scope"]["lock"]),"guardian":tuple(arm["scope"]["guardian"])}
try:
    custody=OriginalLaunchCustody(arm["packet"],**scope)
except (RuntimeError,OSError) as exc:
    emit(dict(armed=False,reason=str(exc)))
    raise SystemExit(0)
emit(dict(armed=True))
mode=line()["mode"]
calls=[]
def marker():
    calls.append("start marker")
    if mode=="late":
        emit(dict(markerPaused=True))
        assert line()=={"resume":True}
    return "marker completed"
try:
    ok=custody.spawn_once(marker)
    emit(dict(started=True,result=ok,calls=len(calls)))
except RuntimeError as exc:
    emit(dict(started=False,reason=str(exc),calls=len(calls),retained=custody.spawned is not None))
if mode!="alive":
    try:
        custody.spawn_once(marker)
    except RuntimeError as exc:
        emit(dict(retryRejected=str(exc).endswith("START_CONSUMED"),calls=len(calls)))
assert line()=={"exit":True}
"""


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


class Actor:
    def __init__(self, source, *args):
        self.process = subprocess.Popen([sys.executable,"-I","-B","-S","-c",ACTOR_BOOT + source,
                                        str(ROOT), json.dumps(EXPECTED), *args],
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
        sys.argv = [argv[0], str(ROOT), json.dumps(EXPECTED)]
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
    guardian = Actor(GUARDIAN, str(CANDIDATE), CANDIDATE_SHA, str(state), mode)
    parent = None
    try:
        ready = guardian.receive()
        require(ready["ready"], "Guardian not live")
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
        if mode == "foreign-lock":
            packet["lock"] = [lock[0], "0" * 32]
        scope = {"operation":mode, "reservation":ready["reservation"], "guardian":guardian_pin, "lock":lock}
        parent.send({"packet":packet,"scope":scope})
        result = parent.receive()
        if mode == "foreign-lock":
            require(result == {"armed":False,"reason":"R4_LAUNCH_CUSTODY_HANDOFF_SCOPE"}, "Wrong lock accepted")
            require(parent.process.wait(timeout=10) == 0, "Rejected parent exit")
            expect_busy(api, lock_path)
            guardian.shutdown()
            assert_free(api, lock_path, lock)
            return "independently pinned lock mismatch refused"

        require(result == {"armed":True}, "Handoff failed")
        expect_busy(api, lock_path)
        if mode == "before":
            guardian.shutdown()
            expect_busy(api, lock_path)
        parent.send({"mode":mode})
        if mode == "late":
            require(parent.receive() == {"markerPaused":True}, "Marker not paused")
            guardian.shutdown()
            expect_busy(api, lock_path)
            parent.send({"resume":True})
        result = parent.receive()
        if mode == "alive":
            require(result == {"started":True,"result":"marker completed","calls":1}, "Live spawn")
            parent.shutdown()
            expect_busy(api, lock_path)
            guardian.shutdown()
        else:
            require(result == {"started":False,"reason":"R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED",
                               "calls":int(mode == "late"),"retained":mode == "late"}, "Lost guardian outcome")
            require(parent.receive() == {"retryRejected":True,"calls":int(mode == "late")}, "Retry accepted")
            expect_busy(api, lock_path)
            parent.shutdown()
        assert_free(api, lock_path, lock)
        require((state / "active.json").is_file() and not list(state.glob("*-released.json")), "Unexpected release")
        return {
            "alive":"one marker while both processes hold the original lease",
            "before":"custodian exit before dispatch prevents marker and holds exclusion",
            "late":"custodian exit inside marker retains result and exclusive lease",
        }[mode]
    finally:
        if parent is not None:
            parent.cleanup()
        guardian.cleanup()


def main():
    require(os.environ.get("COMPUTERNAME", "").casefold() == "dsg-shared", "Wrong host")
    api = load_api()
    checks = []
    for mode in ("alive", "before", "late", "foreign-lock"):
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=ROOT) as folder:
            scratch = Path(folder)
            require(scratch.resolve().parent == ROOT.resolve(), "Scratch containment")
            checks.append(exercise(api, scratch, mode))
    print(json.dumps({"schema":"BKL046_API_PROBE_R4_R18_LAUNCH_CUSTODY_NTFS_V1","checks":checks,
                      "releaseCandidateSha256":CANDIDATE_SHA,"pixInsightStarted":False,
                      "nativeAdmissionRequested":False,"canonicalRegistryAccesses":0}, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
