from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).parent
ROOT = HERE.parent
PIN = "a795f1ed23aded300e74980f9e7212b1b9d126f646a75a50be69b803d530e996"
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"


def load(path, pin):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin
    namespace = {"__file__": str(path), "__name__": "pjsr_intent_fixture"}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def reject(call, reason):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == reason
    else:
        raise AssertionError(f"Expected {reason}")


def main(destination):
    module = HERE/"intento.py"
    lib = load(module, PIN)
    state = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
    assert sha256(state.read_bytes()).hexdigest() == ACTIVE
    acl_path = ROOT/"BKL046-MARS-PJSR-SCM-bootstrap-v415/workload.py"
    acl = load(acl_path, lib["ACL_PIN"])
    plan = {"attempt": "a"*32, "bootId": 10, "protectedRootIdentity": "1:2:3", "oldConfig": "b"*64,
            "newConfig": "c"*64, "oldManifest": "d"*64, "newManifest": "e"*64,
            "probeReceipt": "f"*64, "r4Active": ACTIVE}
    approved = {"owner": lib["ADMINS"], "protected": True,
                "entries": sorted(((lib["ADMINS"], 3, 0x1f01ff), (lib["SYSTEM"], 3, 0x1f01ff)))}
    lib["acl_required"](approved, 3, True)
    reject(lambda: lib["acl_required"]({**approved, "owner": lib["SYSTEM"]}, 3, True), "PJSR_INTENT_ACL")
    reject(lambda: lib["acl_required"]({**approved, "entries": [*approved["entries"], ("S-1-5-32-545", 3, 0x1200a9)]}, 3, True),
           "PJSR_INTENT_ACL")
    reject(lambda: lib["record_data"]({**plan, "newManifest": plan["oldManifest"]}), "PJSR_INTENT_SCOPE")
    reject(lambda: lib["administrative_scope"]().__enter__(), "PJSR_INTENT_HOST_SCOPE")
    child_code = """
import json, os, sys
from pathlib import Path
def module(path):
    p=Path(path); scope={"__file__":str(p)}; exec(compile(p.read_bytes(),str(p),"exec"),scope); return scope
lib, acl=module(sys.argv[1]),module(sys.argv[2])
root=Path(sys.argv[3])
with lib["lock_existing"](root,acl,lambda _:None):
    lib["create"](root,json.loads(sys.argv[4]))
    print("LOCKED",flush=True)
    sys.stdin.buffer.read(1)
    os._exit(79)
"""
    with tempfile.TemporaryDirectory(prefix="intent-fixture-", dir=HERE) as name:
        folder = Path(name)
        lock = folder/"transition.lock"
        lock.write_bytes(b"fixture lock")
        task = subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c", child_code,
                                 str(module), str(acl_path), str(folder), json.dumps(plan)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            assert task.stdout.readline().strip() == b"LOCKED"
            try:
                with lib["lock_existing"](folder, acl, lambda _: None):
                    raise AssertionError("Another process held the lock")
            except OSError as exc:
                assert exc.winerror == 32
            assert (folder/"transition-intent.json").exists()
            task.communicate(input=b"x", timeout=5)
            assert task.returncode == 79
            with lib["lock_existing"](folder, acl, lambda _: None):
                expected = lib["readback"](folder, plan, acl["object_id"])
                try:
                    lib["create"](folder, plan)
                except FileExistsError:
                    pass
                else:
                    raise AssertionError("A persisted intent must block every new attempt")
                reject(lambda: lib["readback"](folder, {**plan, "bootId": 11}, acl["object_id"]), "PJSR_INTENT_DRIFT")
                assert lib["readback"](folder, plan, acl["object_id"]) == expected
        finally:
            if task.poll() is None:
                task.kill()
                task.communicate(timeout=5)
    assert sha256(state.read_bytes()).hexdigest() == ACTIVE
    report = {"schema": "BKL046_MARS_PJSR_ADMIN_LOCK_FIXTURE_V1",
              "actualSeparateProcessLock": True, "actualWindowsSharingViolation": 32,
              "reopenedAfterCrash": True, "intentSurvivedCrash": True, "duplicateIntentRejected": True,
              "differentBootIntentRejected": True, "wrongAclRejected": True, "actualAdminScopeTested": False,
              "scmChanged": False, "canonicalWritten": False, "pixInsightStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
