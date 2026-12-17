"""Exercise colocated R4 lease and process creation using a disposable NTFS registry."""
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
BASE = runpy.run_path(str(ROOT / "banco-seconda-ammissione.py"))
Actor, api_factory = BASE["Actor"], BASE["load_api"]
require, rejects = BASE["require"], BASE["rejects"]
assert_free, expect_busy = BASE["assert_free"], BASE["expect_busy"]

CARRIER = r'''
import subprocess
coordinator, digest, scratch = args
folder = Path(scratch).resolve(strict=True)
assert folder.drive == "O:" and folder.name.startswith("DSG-custody-")
source = Path(coordinator).read_bytes()
assert sha256(source).hexdigest() == digest
ns = {"__name__":"reviewed_coordinator_replica"}
exec(compile(source, coordinator, "exec"), ns)
api = LaunchHandles()
self_identity = api.process_identity(api.current())
state = folder / "state"
lease = ns["Lease"]("BKL-051", "colocated-launch-fixture", state, checked_release=True).acquire()
lock_identity = api.lock_identity(lease.handle)
emit(dict(phase="ready", carrier=self_identity, coordinatorPid=lease.record["coordinatorPid"],
          reservation=lease.record["reservation"], lock=lock_identity))
assert line() == {"boundary": True}
# There is no separate process authorized to invoke Popen after this one exits.
assert api.process_identity(api.current()) == self_identity
assert api.lock_identity(lease.handle) == lock_identity and lease.claimed
emit(dict(phase="before_popen"))
assert line() == {"proceed": True}
code = """
from pathlib import Path
import sys,time
root = Path(sys.argv[1])
(root / "child-ready").touch(exist_ok=False)
deadline = time.monotonic() + 20
while not (root / "allow-effect").is_file() and time.monotonic() < deadline:
    time.sleep(0.02)
if not (root / "allow-effect").is_file():
    raise SystemExit(11)
(root / "effect").touch(exist_ok=False)
"""
process = subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c", code, scratch],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           close_fds=True, cwd=scratch)
identity = api.process_identity(int(process._handle))
assert identity[0] == process.pid
emit(dict(phase="child_created", child=identity))
assert line() == {"verify_exit": True}
assert process.wait(timeout=10) == 0
assert api.process_identity(int(process._handle)) == identity
emit(dict(phase="original_exit_confirmed"))
assert line() == {"exit": True}
# Deliberately retain state. This fixture has no release authorization.
lease.close_handle()
'''


def wait_path(path):
    import time
    deadline = time.monotonic() + 8
    while not path.exists():
        require(time.monotonic() < deadline, "witness did not reach controlled barrier")
        time.sleep(0.02)


def inspect_records(api, state):
    result = {}
    for path in sorted(state.glob("*.json")):
        with api.reader(path) as (handle, stream):
            identity, raw = api.snapshot(handle, stream)
            result[path.name] = (identity[0], sha256(raw).hexdigest())
    return result


def stop(process):
    process.kill()
    require(process.wait(timeout=5) != 0, "carrier did not stop")


def exercise(api, folder, case):
    state = folder / "state"
    carrier = Actor(CARRIER, str(BASE["CANDIDATE"]), BASE["CANDIDATE_SHA"], str(folder))
    child = None
    try:
        ready = carrier.receive()
        require(ready["phase"] == "ready" and ready["carrier"][0] == ready["coordinatorPid"],
                "the launcher must own the lease")
        before = inspect_records(api, state)
        require(set(before) == {"active.json", ready["reservation"] + "-acquired.json"},
                "unexpected initial replica records")
        lock = state / "host.lock"
        carrier.send({"boundary": True})
        require(carrier.receive() == {"phase":"before_popen"}, "did not reach last pre-call boundary")
        expect_busy(api, lock)
        (folder / "allow-effect").unlink(missing_ok=True)
        if case == "carrier_lost_before_call":
            stop(carrier.process)
            assert_free(api, lock, tuple(ready["lock"]))
            verdicts = rejects(state, None)
            require(not (folder / "child-ready").exists() and not (folder / "effect").exists(),
                    "witness created after its authorized launcher exited")
            row = dict(childCreated=False, effectObserved=False, contenderVerdicts=verdicts)
        else:
            carrier.send({"proceed": True})
            created = carrier.receive()
            require(created["phase"] == "child_created", "missing original process handle")
            child = api.open_process(0x101000, False, created["child"][0])
            require(child and list(api.process_identity(child)) == created["child"] and api.alive(child),
                    "wrong original witness")
            wait_path(folder / "child-ready")
            require(not (folder / "effect").exists(), "effect before barrier")
            if case == "carrier_lost_with_child":
                stop(carrier.process)
                assert_free(api, lock, tuple(ready["lock"]))
                verdicts = rejects(state, None)
                require(api.alive(child), "child not alive after competing requests")
                (folder / "allow-effect").touch(exist_ok=False)
                require(api.wait(child, 10000) == 0, "orphan witness did not exit")
                exact = tuple(api.process_identity(child)) == tuple(created["child"])
            else:
                verdicts = rejects(state, 32)
                (folder / "allow-effect").touch(exist_ok=False)
                carrier.send({"verify_exit": True})
                require(carrier.receive() == {"phase":"original_exit_confirmed"}, "original exit not verified")
                exact = tuple(api.process_identity(child)) == tuple(created["child"]) and not api.alive(child)
                carrier.shutdown()
            require(exact and (folder / "effect").exists(), "expected original witness effect and exit")
            row = dict(childCreated=True, originalChildExitVerified=True, effectObserved=True,
                       contenderVerdicts=verdicts)
        require(inspect_records(api, state) == before, "replica records changed")
        row["originalRecordsIntact"] = True
        row["releaseReceiptAbsent"] = not list(state.glob("*-released.json"))
        return row
    finally:
        if child:
            try:
                if api.alive(child):
                    (folder / "allow-effect").touch(exist_ok=True)
                    require(api.wait(child, 10000) == 0, "isolated witness still active")
            finally:
                api.close_handle(child)
        carrier.cleanup()


def main():
    report, scratch = map(Path, sys.argv[1:])
    scratch = scratch.resolve(strict=True)
    require(scratch.drive == "O:" and not report.exists(), "use fresh isolated O: scope")
    api = api_factory()
    cases = {}
    for name in ("carrier_live", "carrier_lost_before_call", "carrier_lost_with_child"):
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=scratch) as temp:
            cases[name] = exercise(api, Path(temp), name)
    value = dict(schema="BKL046_R17_COLOCATED_LAUNCH_REPLICA_V1", cases=cases,
                 coordinatorSha256=BASE["CANDIDATE_SHA"], nativeAdmissionRequested=False,
                 canonicalRegistryAccesses=0, pixInsightStarted=False)
    with report.open("x", encoding="utf-8") as file:
        json.dump(value, file, sort_keys=True, indent=2)
        file.write("\n")
    print(json.dumps(value, sort_keys=True))


if __name__ == "__main__":
    main()
