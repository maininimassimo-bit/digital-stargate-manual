"""Qualify release outcomes under the exact R18 R2 protocol on isolated NTFS."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
BASE = runpy.run_path(str(ROOT / "banco-seconda-ammissione.py"))
Actor, require = BASE["Actor"], BASE["require"]

PARENT = """
api = LaunchHandles()
pid, birth = api.process_identity(api.current())
emit(dict(pid=pid, creationFiletime=birth))
assert line() == {"exit": True}
"""

GUARDIAN = """
import builtins
file, digest, scratch, case = args
state = Path(scratch).resolve(strict=True)
assert state.name == "state" and state.parent.name.startswith("DSG-custody-") and state.drive == "O:"
raw = Path(file).read_bytes()
assert sha256(raw).hexdigest() == digest
scope = {"__name__":"reviewed_r18_r2_release_fixture"}
exec(compile(raw, file, "exec"), scope)
if case == "response_lost":
    def emit_guardian(value, *, flush):
        if json.loads(value).get("status") == "LEASE_RELEASED":
            raise BrokenPipeError("FIXTURE_ACK_DROPPED_AFTER_COMMIT")
        builtins.print(value, flush=flush)
    scope["print"] = emit_guardian
if case == "disposition_failed":
    def refused(self, handle):
        raise OSError("FIXTURE_DISPOSITION_FAILED_AFTER_RECEIPT")
    scope["WindowsFiles"].delete_on_close = refused
try:
    raise SystemExit(scope["serve"]("BKL-051", "release-fixture", state, scope["scan_pixinsight"]))
except (RuntimeError, OSError) as exc:
    emit(dict(releaseError=str(exc)))
    raise SystemExit(51)
"""


def fingerprint(api, path):
    with api.reader(path) as (handle, stream):
        metadata, raw = api.snapshot(handle, stream)
    return metadata[0], sha256(raw).hexdigest(), raw


def exercise(api, scratch, case):
    state = scratch / "state"
    state.mkdir()
    guardian = Actor(GUARDIAN, str(BASE["CANDIDATE"]), BASE["CANDIDATE_SHA"], str(state), case)
    parent = None
    try:
        ready = guardian.receive()
        parent = Actor(PARENT)
        original = parent.receive()
        require(ready["status"] == "LEASE_READY" and original["pid"] == parent.process.pid, "invalid principals")
        guardian.send(dict(command="BIND_ORIGINAL", **original))
        bound = guardian.receive()
        require(bound.get("status") == "ORIGINAL_BOUND" and bound["pid"] == original["pid"] and
                bound["creationFiletime"] == original["creationFiletime"], ("wrong original parent", bound))
        reservation = ready["reservation"]
        records = {"active":state / "active.json",
                   "acquired":state / (reservation + "-acquired.json"),
                   "original":state / (reservation + "-original.json")}
        receipt_path = state / (reservation + "-released.json")
        before = {name:fingerprint(api, path) for name, path in records.items()}
        parent.shutdown()
        target, separator, mutation = case.partition(":")
        if separator:
            path = records[target]
            if mutation == "same_bytes":
                path.rename(state / (target + ".saved"))
                path.write_bytes(before[target][2])
                current = fingerprint(api, path)
                require(current[0] != before[target][0] and current[1:] == before[target][1:],
                        "fixture did not replace identity only")
            else:
                path.write_bytes(before[target][2] + b" ")
                current = fingerprint(api, path)
                require(current[0] == before[target][0] and current[1] != before[target][1],
                        "fixture did not change bytes in place")
        at_dispatch = {name:fingerprint(api, path) for name, path in records.items()}
        guardian.send({"command":"RELEASE"})
        reply = guardian.receive()
        code = guardian.process.wait(timeout=10)
        active = records["active"].exists()
        receipt = receipt_path.exists()
        committed = case in {"valid", "response_lost"}
        require(active is (not committed) and receipt is (committed or case == "disposition_failed"),
                "unexpected release record state")
        ack = reply.get("status")
        if case == "valid":
            require(ack == "LEASE_RELEASED" and code == 0, "valid release not confirmed")
        else:
            expected = ({"response_lost":"FIXTURE_ACK_DROPPED_AFTER_COMMIT",
                         "disposition_failed":"FIXTURE_DISPOSITION_FAILED_AFTER_RECEIPT"}.get(case)
                        if not separator else "R4_RELEASE_RECORD_CHANGED:" + records[target].name)
            require(reply.get("releaseError") == expected and ack is None and code == 51,
                    ("unexpected release error", case, reply))
        for name, path in records.items():
            if name != "active" or active:
                require(fingerprint(api, path) == at_dispatch[name], "controller or coordinator changed a record")
        if receipt:
            content = json.loads(fingerprint(api, receipt_path)[2])
            require(content["reservation"] == reservation and content["parentExitCode"] == 0 and
                    content["milestone"] == "BKL-051" and content["operation"] == "release-fixture",
                    "receipt scope mismatch")
        contender = BASE["rejects"](state, None) if active else None
        return dict(activePresent=active, receiptPresent=receipt, acknowledgement=ack is not None,
                    coordinatorExit=code, originalParentExited=True, contenderVerdicts=contender,
                    releaseRequests=1)
    finally:
        if parent is not None:
            parent.cleanup()
        guardian.cleanup()


def main():
    report, scratch = map(Path, sys.argv[1:])
    scratch = scratch.resolve(strict=True)
    require(scratch.drive == "O:" and not report.exists(), "invalid scratch")
    api = BASE["load_api"]()
    cases = {}
    scenarios = ["valid", "response_lost", "disposition_failed"] + [
        name + ":" + mutation for name in ("active", "acquired", "original")
        for mutation in ("same_bytes", "edited")
    ]
    for scenario in scenarios:
        with tempfile.TemporaryDirectory(prefix="DSG-custody-", dir=scratch) as work:
            cases[scenario] = exercise(api, Path(work), scenario)
    result = dict(schema="BKL046_R17_R18_R2_RELEASE_REPLICA_V1", cases=cases,
                  coordinatorSha256=BASE["CANDIDATE_SHA"], canonicalRegistryAccesses=0,
                  nativeAdmissionRequested=False, pixInsightStarted=False)
    with report.open("x", encoding="utf-8") as file:
        json.dump(result, file, sort_keys=True, indent=2)
        file.write("\n")
    print(json.dumps({name: [row["activePresent"], row["receiptPresent"], row["acknowledgement"]]
                      for name,row in cases.items()}, sort_keys=True))


if __name__ == "__main__":
    main()
