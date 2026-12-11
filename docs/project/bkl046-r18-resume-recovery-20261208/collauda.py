"""Test ordered resume evidence across abrupt custodian termination on DSG-Shared."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

SOURCES = {
    "API-probe-R4-Custodia-Avvio": "adf44510388551c55a63bcaae8a9995ff703f365cd429a9158a086a9af10a76a",
    "API-probe-R4-Custodia-Figlio": "e3d9c4f668bbb6c513d32cc50078341791a772106925a01e9c8802e29391e9f6",
    "API-probe-R4-Creazione-Sospesa": "db9703f3626fea3728e5caf5a18e483b71b8ed2d3b95426ae3db0e8304fe393d",
    "API-probe-R4-Ripresa-Custode": "7dc4f29d3e1f3f7f07bf414aa09760deb4d330262fe2fdf7ef8d5e2206e189e3",
}
CODES = {"nominal": 0, "intent-before-call": 71, "call-before-receipt": 72, "receipt-before-response": 73}

JOURNAL = r"""
from hashlib import sha256
import json
import os
from pathlib import Path

def wire(document):
    return json.dumps(document,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")+b"\n"

def durable_new(path, data):
    with path.open("xb") as stream:
        if stream.write(data)!=len(data):
            raise OSError("Partial journal write")
        stream.flush()
        os.fsync(stream.fileno())

def consumed(root, pin):
    raw=wire(dict(schema="R18_STAGED_RESUME_CONSUMED_V1",pin=pin))
    try:
        durable_new(root/"consumed.json",raw)
    except FileExistsError:
        return None
    return sha256(raw).hexdigest()

def returned(root, intent_sha, count):
    if count!=1:
        raise ValueError("Unexpected suspension count")
    durable_new(root/"resume-returned.json",wire(dict(schema="R18_RESUME_RETURNED_V1",
                                                    intentSha256=intent_sha,previousSuspendCount=count)))

def readback(root, pin):
    expected=wire(dict(schema="R18_STAGED_RESUME_CONSUMED_V1",pin=pin))
    raw=(root/"consumed.json").read_bytes()
    if raw!=expected:
        return "INTENT_UNTRUSTED_NO_RETRY"
    receipt=root/"resume-returned.json"
    if not receipt.exists():
        return "OUTCOME_UNKNOWN_NO_RETRY"
    expected_receipt=wire(dict(schema="R18_RESUME_RETURNED_V1",intentSha256=sha256(raw).hexdigest(),
                               previousSuspendCount=1))
    return ("RETURN_RECORDED_NO_RETRY" if receipt.read_bytes()==expected_receipt
            else "RECEIPT_UNTRUSTED_NO_RETRY")
"""

RESUME_BODY = """                    journal=state.parent/"journal"
                    intent_sha=consumed(journal,must_match)
                    assert intent_sha is not None
                    if operation=="intent-before-call":
                        os._exit(71)
                    assert lease.handle is not None and api.alive(process)
                    count=resume(thread)
                    assert count==1
                    if operation=="call-before-receipt":
                        os._exit(72)
                    returned(journal,intent_sha,count)
                    if operation=="receipt-before-response":
                        os._exit(73)
"""

RECOVERY = """
import sys
root=Path(sys.argv[1])
pin=json.loads(sys.argv[2])
result=readback(root,pin)
same_request_blocked=consumed(root,pin) is None
wrong_pin=dict(pin,tid=pin["tid"]+1)
altered_request_blocked=consumed(root,wrong_pin) is None
print(json.dumps(dict(state=result,sameRequestBlocked=same_request_blocked,
                      alteredRequestBlocked=altered_request_blocked)))
"""


def require(value, detail):
    if not value:
        raise AssertionError(detail)


def verified_bases():
    result = []
    for name, digest in SOURCES.items():
        path = Path(f"O:/BKL046-{name}-R18-20261208/collauda.py")
        require(sha256(path.read_bytes()).hexdigest() == digest, path.name)
        result.append(runpy.run_path(str(path)))
    return result


def code_for_guardian(base, last):
    original = last["guardian_code"](base)
    check_and_resume = "                    assert lease.handle is not None and api.alive(process)\n                    assert resume(thread)==1\n"
    require(original.count(check_and_resume) == 1, "Resume insertion point")
    return JOURNAL + original.replace(check_and_resume, RESUME_BODY)


def hashes_at(folder):
    return {path.name: sha256(path.read_bytes()).hexdigest() for path in folder.glob("*.json")}


def recover(journal, pin):
    before = hashes_at(journal)
    result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", JOURNAL + RECOVERY,
                             str(journal), json.dumps(pin)], capture_output=True, check=True, timeout=10)
    require(before == hashes_at(journal), "Recovery rewrote the journal")
    return json.loads(result.stdout)


def stage(base, previous, last, api, job, guardian, scratch, ready, identity, mode):
    g = api.open_process(0x1000, False, guardian.process.pid)
    if not g:
        raise ct.WinError(ct.get_last_error())
    try:
        guardian_pin = api.process_identity(g)
    finally:
        api.close_handle(g)
    parent = base["Actor"](last["PARENT"], str(scratch), base["ACTOR_BOOT"],
                           str(base["ROOT"]), json.dumps(base["EXPECTED"]), previous["WITNESS"])
    try:
        job.add_actor(parent.process.pid)
        guardian.send(parent.receive())
        packet = guardian.receive()
        parent.send(dict(packet=packet, scope=dict(operation=mode, reservation=ready["reservation"],
                                                    guardian=guardian_pin, lock=identity)))
        parent.send({"create": True})
        staged = parent.receive()
        return parent, dict(staged, reservation=ready["reservation"], lock=list(identity))
    except BaseException:
        parent.cleanup()
        raise


def exercise(base, previous, suspended, last, api, scratch, mode):
    state = scratch / "state"
    state.mkdir()
    journal = scratch / "journal"
    journal.mkdir()
    lock = state / "host.lock"
    lock.touch(exist_ok=False)
    identity = base["lock_identity"](api, lock)
    job = suspended["FixtureJob"](api)
    guardian = None
    parent = None
    child = None
    try:
        guardian = base["Actor"](code_for_guardian(base, last), str(base["CANDIDATE"]),
                                 base["CANDIDATE_SHA"], str(state), mode)
        ready = guardian.receive()
        require(ready["ready"], "Guardian readiness")
        parent, pin = stage(base, previous, last, api, job, guardian, scratch, ready, identity, mode)
        child = api.open_process(0x101000, False, pin["pid"])
        if not child:
            raise ct.WinError(ct.get_last_error())
        require(api.process_identity(child) == (pin["pid"], pin["birth"]), "Witness identity")
        job.verify_member(child)
        require(api.alive(child) and not (scratch / "witness.json").exists(), "Initially suspended")
        before = hashes_at(state)
        require(len(before) == 3 and "active.json" in before, "Expected retained records")
        parent.send({"transfer": True})
        handoff = parent.receive()
        require(handoff["sourceClosed"] is True, "Source thread handle must be closed")
        guardian.send(dict(pin=pin, handoff=handoff))
        require(guardian.receive() == {"accepted": True}, "Thread binding")
        request = {"resume": ready["reservation"]}
        guardian.send(request)
        require(guardian.receive() == {"checkpoint": "request-verified"}, "Resume request verified")
        guardian.send({"commit": True})
        if mode == "nominal":
            require(guardian.receive() == {"resumedByCustodian": True, "resumeCalls": 1}, "Custodian reply")
            guardian.send(request)
            require(guardian.receive() == {"replayRejected": True, "resumeCalls": 1}, "Live replay")
            guardian.shutdown()
        else:
            require(guardian.process.wait(timeout=10) == CODES[mode], "Crash injection code")

        require(guardian.process.returncode == CODES[mode], "Unverified custodian exit")
        restarted = recover(journal, pin)
        confirmed = mode in {"nominal", "receipt-before-response"}
        require(restarted == dict(state=("RETURN_RECORDED_NO_RETRY" if confirmed
                                         else "OUTCOME_UNKNOWN_NO_RETRY"),
                                  sameRequestBlocked=True, alteredRequestBlocked=True), "Recovery result")
        resumed = mode != "intent-before-call"
        if resumed:
            witness = previous["await_witness"](scratch / "witness.json")
            require((witness["pid"], witness["birth"], witness["lock"]) ==
                    (pin["pid"], pin["birth"], list(identity)), "Inherited witness lock")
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
        require(hashes_at(state) == before and not list(state.glob("*-released.json")), "Registry changed")
        return dict(case=mode, custodianExitCode=CODES[mode], responseObserved=mode=="nominal",
                    durableReturnReceiptObserved=confirmed, witnessRan=resumed,
                    separateProcessRecovery=restarted, exclusiveWhileWitnessAlone=True,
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
    base, previous, suspended, last = verified_bases()
    require(sha256(base["CANDIDATE"].read_bytes()).hexdigest() == base["CANDIDATE_SHA"], "R18 candidate")
    api = base["load_api"]()
    root = Path(__file__).resolve().parent
    records = []
    for mode in CODES:
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=root) as folder:
            scratch = Path(folder).resolve()
            require(scratch.parent == root, "Scratch containment")
            records.append(exercise(base, previous, suspended, last, api, scratch, mode))
    print(json.dumps(dict(schema="BKL046_R18_RESUME_PROCESS_CRASH_RECOVERY_V1", cases=records,
                          canonicalRegistryAccesses=0, nativeAdmissionRequested=False, pixInsightStarted=False,
                          powerLossTested=False, crashInsideSyscallTested=False, productionQualified=False),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
