"""Exercise the real R18 lease across a Windows witness-process creation."""
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import tempfile
import time

BASE = Path("O:/BKL046-API-probe-R4-Custodia-Avvio-R18-20261208/collauda.py")
BASE_PIN = "adf44510388551c55a63bcaae8a9995ff703f365cd429a9158a086a9af10a76a"

WITNESS = """
from pathlib import Path
import ctypes
import os
import time
folder, value, mode = args
root = Path(folder)
api = LaunchHandles()
identity = None
if mode == "explicit":
    handle = int(value)
    identity = list(api.lock_identity(handle))
prepared = root / "witness.partial"
prepared.write_text(json.dumps(dict(pid=os.getpid(), birth=api.process_identity(api.current())[1],
                                   lock=identity)), encoding="ascii")
prepared.replace(root / "witness.json")
deadline = time.monotonic() + 30
while not (root / "finish").is_file() and time.monotonic() < deadline:
    time.sleep(.025)
"""

PARENT = """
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
def spawn_witness():
    global calls
    calls+=1
    emit(dict(precheckPassed=True))
    assert line()=={"continue":True}
    handle=custody.lock[0]
    startup=subprocess.STARTUPINFO()
    if mode=="explicit":
        os.set_handle_inheritable(handle,True)
        startup.lpAttributeList={"handle_list":[handle]}
    try:
        witness_proc=subprocess.Popen([sys.executable,"-I","-B","-S","-c",boot+witness,
                    base,expected,folder,str(handle),mode],close_fds=True,startupinfo=startup,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    finally:
        if mode=="explicit":
            os.set_handle_inheritable(handle,False)
            api.require_private(handle)
    return witness_proc
try:
    custody.spawn_once(spawn_witness)
    raise AssertionError("Unexpected successful postcheck")
except RuntimeError as err:
    emit(dict(reason=str(err),pid=custody.spawned.pid if custody.spawned else None,calls=calls))
try:
    custody.spawn_once(spawn_witness)
    raise AssertionError("Unexpected retry")
except RuntimeError as err:
    emit(dict(retryRejected=str(err).endswith("START_CONSUMED"),calls=calls))
assert line()=={"exit":True}
"""


def require(value, detail):
    if not value:
        raise AssertionError(detail)


def await_witness(path):
    until = time.monotonic() + 10
    while time.monotonic() < until:
        if path.is_file():
            return json.loads(path.read_bytes())
        time.sleep(.025)
    raise TimeoutError("Witness readiness")


def exercise(base, api, scratch, mode):
    state = scratch / "state"
    state.mkdir()
    lock_path = state / "host.lock"
    lock_path.touch(exist_ok=False)
    lock = base["lock_identity"](api, lock_path)
    guardian = base["Actor"](base["GUARDIAN"], str(base["CANDIDATE"]), base["CANDIDATE_SHA"], str(state), mode)
    parent = None
    witness_handle = None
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
        parent = base["Actor"](PARENT, str(scratch), mode, base["ACTOR_BOOT"],
                               str(base["ROOT"]), json.dumps(base["EXPECTED"]), WITNESS)
        guardian.send(parent.receive())
        packet = guardian.receive()
        scope = dict(operation=mode, reservation=ready["reservation"], guardian=guardian_pin, lock=lock)
        parent.send(dict(packet=packet, scope=scope))
        require(parent.receive() == {"armed": True}, "Handoff failed")
        before = {p.name: sha256(p.read_bytes()).hexdigest() for p in state.glob("*.json")}
        require(len(before) == 3 and "active.json" in before, "Expected retained records")
        base["expect_busy"](api, lock_path)

        parent.send({"start": True})
        require(parent.receive() == {"precheckPassed": True}, "Precheck checkpoint")
        guardian.shutdown()
        base["expect_busy"](api, lock_path)
        parent.send({"continue": True})
        outcome = parent.receive()
        require(outcome["reason"] == "R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED" and
                isinstance(outcome["pid"], int) and outcome["calls"] == 1, "Postcheck custody")
        require(parent.receive() == {"retryRejected": True, "calls": 1}, "Retry rejected")
        witness = await_witness(scratch / "witness.json")
        require(witness["pid"] == outcome["pid"], "Witness association")
        witness_handle = api.open_process(0x101000, False, witness["pid"])
        if not witness_handle:
            raise ctypes.WinError(ctypes.get_last_error())
        require(api.process_identity(witness_handle) == (witness["pid"], witness["birth"]), "Witness identity")
        require(witness["lock"] == (list(lock) if mode == "explicit" else None), "Inherited file identity")

        parent.shutdown()
        require(api.alive(witness_handle), "Witness exited too early")
        if mode == "explicit":
            base["expect_busy"](api, lock_path)
        else:
            base["assert_free"](api, lock_path, lock)
        (scratch / "finish").touch(exist_ok=False)
        require(api.wait(witness_handle, 10000) == 0, "Witness exit")
        base["assert_free"](api, lock_path, lock)
        after = {p.name: sha256(p.read_bytes()).hexdigest() for p in state.glob("*.json")}
        require(after == before and not list(state.glob("*-released.json")), "Registry changed")
        return dict(case=mode, guardianExitedBetweenChecks=True, witnessCreated=True,
                    reportedPostcheckFailure=True, retryRejected=True,
                    exclusiveWhileWitnessAlone=mode == "explicit", lockReopenedAfterWitnessExit=True,
                    retainedRecordsUnchanged=len(before), ordinaryReleaseReceipt=False)
    finally:
        (scratch / "finish").touch(exist_ok=True)
        if parent is not None:
            parent.cleanup()
        guardian.cleanup()
        if witness_handle:
            try:
                require(api.wait(witness_handle, 10000) == 0, "Witness cleanup")
            finally:
                api.close_handle(witness_handle)


def main():
    require(os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED", "Wrong host")
    require(sha256(BASE.read_bytes()).hexdigest() == BASE_PIN, "R18 fixture pin")
    base = runpy.run_path(str(BASE))
    require(sha256(base["CANDIDATE"].read_bytes()).hexdigest() == base["CANDIDATE_SHA"], "R18 candidate pin")
    api = base["load_api"]()
    root = Path(__file__).resolve().parent
    records = []
    for mode in ("explicit", "omitted"):
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=root) as folder:
            scratch = Path(folder).resolve()
            require(scratch.parent == root, "Scratch containment")
            records.append(exercise(base, api, scratch, mode))
    print(json.dumps(dict(schema="BKL046_R18_WITNESS_INHERITED_LEASE_V1", fixtureSha256=BASE_PIN,
                          releaseCandidateSha256=base["CANDIDATE_SHA"], cases=records,
                          canonicalRegistryAccesses=0, nativeAdmissionRequested=False,
                          pixInsightStarted=False, productionQualified=False),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
