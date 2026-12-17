import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).parent
RECEIPT = "6cd9ff98fb5abd59d3d83ed0ea502229af7d6f381c851f734388d8450bf095f5"
WORKLOAD = "9456159f58f8983400074cab6ed22ab8c1e72b740336a9b21784fa4f731ff315"
STATE = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
ACTIVE = "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"


def read(path, pin):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == pin
    return raw


def reject(fn, reason):
    try:
        fn()
    except (ValueError, FileNotFoundError) as error:
        assert (reason is None and isinstance(error, FileNotFoundError)) or str(error) == reason
    else:
        raise AssertionError(f"Expected {reason}")


def main(destination):
    initial = read(STATE, ACTIVE)
    source = HERE/"ricevuta.py"
    lib = {"__file__": str(source), "__name__": "pjsr_receipt_fixture"}
    exec(compile(read(source, RECEIPT), str(source), "exec"), lib)
    load = HERE/"workload.py"
    compile(read(load, WORKLOAD), str(load), "exec")
    me = lib["current_process"]()
    kernel = lib["kernel"]
    native = kernel.GetProcessTimes
    native.argtypes = [w.HANDLE] + [ct.POINTER(w.FILETIME)]*4
    native.restype = w.BOOL
    times = [w.FILETIME() for _ in range(4)]
    assert native(kernel.GetCurrentProcess(), *(ct.byref(record) for record in times))
    actual_creation_time = times[0].dwHighDateTime << 32 | times[0].dwLowDateTime
    assert me["session"] > 0 and int(me["createdFiletime"]) == actual_creation_time
    assert me == lib["current_process"]()

    synthetic = {**me, "session": 0}
    policy_pin, attempt, bundle_pin = "b"*64, "a"*32, "c"*64
    key_child = {"created": True, "publicSha256": "d"*64, "bundleSha256": bundle_pin}
    r4 = {"reservation": "4cbfc473-7bd6-4314-a58c-92728127a9e8", "releaseAbsent": True, "writeRightsDenied": 60}
    r4["verifiedSha256"] = {"active.json": ACTIVE, r4["reservation"]+"-acquired.json": ACTIVE,
                           r4["reservation"]+"-original.json": "e"*64}
    r4["recordIdentities"] = {name: (1, 2, i+3) for i, name in enumerate(r4["verifiedSha256"])}
    receipt = lib["create"](attempt, policy_pin, synthetic, key_child, r4)
    intent = {"attempt": attempt, "workerPolicySha256": policy_pin, "bootId": me["bootId"]}
    scm = {"service": lib["SERVICE"], "process": synthetic, "state": "Stopped", "exitCode": 0, "serviceExit": 0}
    verify = lib["verify"]
    cases = []
    with tempfile.TemporaryDirectory(prefix="receipt-fixture-", dir=HERE) as name:
        folder = Path(name)
        target = folder/lib["NAME"]
        command = "from pathlib import Path; import os,sys; Path(sys.argv[1]).write_bytes(b'fixture bundle'); os._exit(79)"
        process = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", command,
                                  str(folder/"bootstrap.dpapi.json")], capture_output=True, timeout=5)
        assert process.returncode == 79
        lib["absent"](target)
        reject(lambda: verify(target.read_bytes(), intent, scm, bundle_pin, r4), None)
        reject(lambda: lib["absent"](folder/"bootstrap.dpapi.json"), "PJSR_RECEIPT_OUTPUT_ALREADY_PRESENT")
        cases.append("crashAfterBundleBeforeReceipt")
        assert lib["publish"](folder, receipt) == sha256(receipt).hexdigest()
        assert verify(target.read_bytes(), intent, scm, bundle_pin, r4)["receiptSha256"] == sha256(receipt).hexdigest()
        reject(lambda: lib["publish"](folder, receipt), "PJSR_RECEIPT_OUTPUT_ALREADY_PRESENT")
        assert target.read_bytes() == receipt
        cases.append("secondPublication")
        for label, fn, reason in (
            ("staleAttempt", lambda: verify(receipt, {**intent, "attempt": "0"*32}, scm, bundle_pin, r4), "PJSR_RECEIPT_STALE_ATTEMPT"),
            ("changedBoot", lambda: verify(receipt, {**intent, "bootId": me["bootId"]+1}, scm, bundle_pin, r4), "PJSR_RECEIPT_STALE_ATTEMPT"),
            ("scmTimeout", lambda: verify(receipt, intent, {**scm, "state": "Running"}, bundle_pin, r4), "PJSR_RECEIPT_SCM_RESULT"),
            ("serviceFailedAfterReceipt", lambda: verify(receipt, intent, {**scm, "serviceExit": 13}, bundle_pin, r4), "PJSR_RECEIPT_SCM_RESULT"),
            ("wrongPid", lambda: verify(receipt, intent, {**scm, "process": {**synthetic, "pid": me["pid"]+1}}, bundle_pin, r4),
             "PJSR_RECEIPT_SCM_RESULT"),
            ("changedBundle", lambda: verify(receipt, intent, scm, "0"*64, r4), "PJSR_RECEIPT_READBACK_DRIFT"),
            ("driftAfterCompletion", lambda: verify(receipt, intent, scm, bundle_pin, {**r4, "releaseAbsent": False}), "PJSR_RECEIPT_READBACK_DRIFT"),
            ("bootstrapReopenedExistingBundle", lambda: lib["create"](attempt, policy_pin, synthetic, {**key_child, "created": False}, r4),
             "PJSR_RECEIPT_BUNDLE_NOT_NEW"),
        ):
            reject(fn, reason)
            cases.append(label)
        assert verify(target.read_bytes(), intent, scm, bundle_pin, r4)["publicSha256"] == key_child["publicSha256"]
    assert read(STATE, ACTIVE) == initial
    result = {"schema": "BKL046_MARS_PJSR_BOOTSTRAP_COMPLETION_FIXTURE_V1", "fixtureWindowsTelemetry": True,
              "creationComparedWithWin32": True, "exclusiveReceiptReadback": True,
              "terminalRereadAfterLostObserverResponse": True, "negativeCases": cases,
              "scmObservationSimulated": True, "fixtureBundleOnly": True,
              "installedServiceUsed": False, "admitted": False, "pixInsightStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, sort_keys=True, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
