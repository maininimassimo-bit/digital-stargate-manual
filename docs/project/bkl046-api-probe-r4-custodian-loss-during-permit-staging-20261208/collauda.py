"""Exercise pre-effects release with the real R18 R2 custodian and a Node witness."""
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
from contextlib import ExitStack
import importlib.util
import subprocess
import time
from pathlib import Path
import os

node, candidate, work_name = map(Path, args)
root = candidate.resolve(strict=True).parent
work = work_name.resolve(strict=True)
assert work.drive == "O:" and work.parent.name.startswith("DSG-custody-")
module = importlib.util.spec_from_file_location("permit", candidate)
permit = importlib.util.module_from_spec(module)
assert sha256(candidate.read_bytes()).hexdigest()=="3e13a8ae29ada1c9eda1ed6f917782eb2af386ca9d00f19b8cb72fec2cd53f82"
module.loader.exec_module(permit)
writer_path = root / "pubblica.py"
assert sha256(writer_path.read_bytes()).hexdigest()=="17c95fab0343373ad017aa7cd1bf5f8c4fc8d0f7d0b9d3bcdc674c7be7080e92"
writer_module = importlib.util.spec_from_file_location("permit_writer", writer_path)
writer = importlib.util.module_from_spec(writer_module)
writer_module.loader.exec_module(writer)

api = LaunchHandles()
pid, birth = api.process_identity(api.current())
emit(dict(pid=pid, creationFiletime=birth))
arm = line()
scope = dict(arm["scope"], lock=tuple(arm["scope"]["lock"]), guardian=tuple(arm["scope"]["guardian"]))
custody = OriginalLaunchCustody(arm["packet"], **scope)

state = work.parent / "state"
reservation = scope["reservation"]
names = ("active.json", reservation + "-acquired.json", reservation + "-original.json")
binding = dict(operationRef=scope["operation"], sessionNonce="a"*32,
               planSha256="b"*64, implementationSha256="c"*64)
sources = []
for role in ("statistics", "uint16-frame", "pair-statistics", "adapter", "compatibility-probe", "owner"):
    raw = b"sentinel();" if role == "statistics" else b"/* fixture source */"
    sources.append(dict(role=role, raw=raw, sha256=sha256(raw).hexdigest()))
entry, token = permit.entry(sources, binding, work.as_posix(), deadline_ms=int(time.time()*1000)+20000,
                            maximum_seconds=12, wait_seconds=1)
entry_path = work / "entry.js"
with entry_path.open("xb") as file:
    file.write(entry)
with ExitStack() as held:
    workspace = held.enter_context(api.directory(work))
    workspace_id = api.identity(workspace)
    entry_handle, entry_stream = held.enter_context(api.reader(entry_path))
    entry_original = (api.identity(entry_handle), sha256(entry_stream.read()).hexdigest())
    rows = []
    for name in names:
        handle, stream = held.enter_context(api.reader(state/name))
        rows.append((handle, stream, api.snapshot(handle, stream)))
    _, active = rows[0][2]
    current = json.loads(active)
    assert (current["operation"], current["reservation"], current["coordinatorPid"]) == (
        scope["operation"], scope["reservation"], scope["guardian"][0])
    emit({"armed": True})
    assert line() == {"start":True}

    def start_child():
        emit({"passedLaunchCheck":True})
        assert line() == {"startChild":True}
        return subprocess.Popen([str(node), str(root / "esegui-testimone.cjs"), str(entry_path),
                                 "none", str(work / "witness-go")], cwd=work, stdout=subprocess.PIPE)

    child = custody.spawn_original_once(start_child)
    try:
        child_id = api.process_identity(int(child._handle))
        assert child_id[0] == child.pid and child.poll() is None
        emit({"nodeIdentity":child_id})
        request = line()
        assert set(request) == {"publish","identity"} and request["publish"] is True

        checks = 0

        def verify_original():
            global checks
            checks += 1
            if checks == 2:
                stage = list(work.glob("*.pending"))
                assert len(stage) == 1 and not (work / permit.LEAF).exists()
                emit({"staged":stage[0].name})
                assert line() == {"continuePublication":True}
            custody.verify_after_capture(child)
            assert child.poll() is None and api.process_identity(int(child._handle)) == child_id == tuple(request["identity"])
            assert api.identity(workspace) == workspace_id
            entry_stream.seek(0)
            assert (api.identity(entry_handle), sha256(entry_stream.read()).hexdigest()) == entry_original
            assert all(api.snapshot(handle, stream) == original for handle, stream, original in rows)
            return True

        failure = None
        try:
            writer.publish(work, token, verify_original)
        except (RuntimeError, AssertionError) as error:
            failure = str(error) or "WRONG_ORIGINAL_PROCESS"
        emit({"published": (work / permit.LEAF).is_file(), "reason":failure})
        proof = json.loads(child.communicate(timeout=10)[0])
        assert child.returncode == 0 and api.process_identity(int(child._handle)) == child_id
        emit({"proof":proof, "sameOriginalNodeExit":True})
        assert line() == {"exit":True}
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=5)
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


def exercise(api, scratch, node, mode):
    state = scratch / "state"
    state.mkdir()
    lock = state / "host.lock"
    lock.touch(exist_ok=False)
    pin = lock_identity(api, lock)
    operation = "1" * 32
    work = scratch / operation
    work.mkdir()
    guardian = Actor(SERVE, str(CANDIDATE), CANDIDATE_SHA, str(state), "BKL-051", operation, "original")
    parent = None
    try:
        ready = guardian.receive()
        require(ready["status"] == "LEASE_READY" and tuple(ready["lock"]) == pin, "original lease not live")
        parent = Actor(PARENT, str(node), str(ROOT / "permesso.py"), str(work))
        identity = parent.receive()
        guardian.send({"command":"BIND_ORIGINAL", "pid":identity["pid"],
                       "creationFiletime":str(identity["creationFiletime"])})
        bound = guardian.receive()
        require(bound["status"] == "ORIGINAL_BOUND", "original parent not bound")
        reservation = ready["reservation"]
        names = ("active.json", reservation + "-acquired.json", reservation + "-original.json")
        records = {name:(state/name).read_bytes() for name in names}
        parent.send({"packet":bound["launchCustody"], "scope":dict(operation=operation,
                    reservation=reservation, guardian=ready["guardian"], lock=pin)})
        require(parent.receive() == {"armed":True}, "handoff rejected")
        parent.send({"start":True})
        require(parent.receive() == {"passedLaunchCheck":True}, "launch checkpoint")
        parent.send({"startChild":True})
        child_id = parent.receive()["nodeIdentity"]
        request_id = list(child_id)
        if mode == "wrongOriginal":
            request_id[1] = str(int(request_id[1]) + 1)
        if mode == "lostBeforePermit":
            guardian.process.kill()
            guardian.process.wait(timeout=5)
        expect_busy(api, lock)
        parent.send({"publish":True,"identity":request_id})
        stage_denial = None
        if mode not in ("wrongOriginal","lostBeforePermit"):
            name = parent.receive()["staged"]
            require(Path(name).name == name and name.startswith(".effects-permit-")
                    and name.endswith(".pending") and not (work / "native-effects-permit.bin").exists(), "stage scope")
            try:
                staged = api.open(work / name, 0x80000000, 7, 0)
            except OSError as error:
                require(error.winerror == 32, error)
                stage_denial = error.winerror
            else:
                api.close_handle(staged)
                raise AssertionError("stage did not hold exclusive Windows handle")
            if mode == "lostAtStage":
                guardian.process.kill()
                guardian.process.wait(timeout=5)
                expect_busy(api, lock)
            parent.send({"continuePublication":True})
        published = parent.receive()
        authorized = mode in ("live", "lostAfterPermit")
        exact_error = {"live":None, "lostAfterPermit":None, "wrongOriginal":"WRONG_ORIGINAL_PROCESS",
                       "lostBeforePermit":"R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED",
                       "lostAtStage":"R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED"}
        require(published == {"published":authorized,"reason":exact_error[mode]}, published)
        if mode == "lostAfterPermit":
            guardian.process.kill()
            guardian.process.wait(timeout=5)
        require(not list(work.glob("*.pending")), "pending permit not cleaned")
        (work / "witness-go").touch(exist_ok=False)
        outcome = parent.receive()
        require(outcome["sameOriginalNodeExit"] and
                outcome["proof"]["effects"] == outcome["proof"]["owner"] == int(authorized)
                and outcome["proof"]["error"] == (None if authorized else "CAL_API_EFFECTS_PERMIT_EXPIRED_OR_CANCELLED"),
                outcome)
        expect_busy(api, lock)
        parent.shutdown()
        if mode in ("live","wrongOriginal"):
            expect_busy(api, lock)
            guardian.cleanup()
        assert_free(api, lock, pin)
        require({name.name for name in state.iterdir()} == set(names) | {"host.lock"} and
                all((state/name).read_bytes()==raw for name,raw in records.items()), "state changed")
        return {"permitPublished":authorized, "publicationFailure":published["reason"],
                "sourceEffects":outcome["proof"]["effects"], "originalNodeExitVerified":True,
                "retainedFixtureRecords":3, "releaseReceiptAbsent":True, "stageReadWin32":stage_denial}
    finally:
        if parent is not None:
            parent.cleanup()
        guardian.cleanup()


def main():
    require(os.environ.get("COMPUTERNAME","").casefold()=="dsg-shared", "wrong host")
    node, scratch, output = (Path(arg).resolve() for arg in sys.argv[1:])
    require(scratch.drive=="O:" and scratch.is_dir() and node.name.casefold()=="node.exe" and not output.exists(),
            "fixture paths")
    api = load_api()
    results = {}
    for mode in ("live", "wrongOriginal", "lostBeforePermit", "lostAtStage", "lostAfterPermit"):
        with tempfile.TemporaryDirectory(dir=scratch,prefix="DSG-custody-") as directory:
            results[mode] = exercise(api, Path(directory), node, mode)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema":"BKL046_API_PROBE_R4_CUSTODIAN_LOSS_DURING_PERMIT_STAGE_V1", "cases":results,
                   "realCoordinatorAndWindowsChild":True, "nativePjsrRuntimeTested":False,
                   "canonicalRegistryAccesses":0, "nativeAdmissionRequested":False, "pixInsightStarted":False},
                  file, sort_keys=True, indent=2)
        file.write("\n")


if __name__=="__main__":
    main()
