"""Replay actual v602 records, followed by isolated negative variants."""
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).parent))
from rileggi import classify, locked_state, sha256

def content(row):
    return json.dumps(row, indent=2).encode()

def main(old_report, scratch):
    report = json.loads(Path(old_report).read_bytes())
    scratch = Path(scratch)
    cases = []
    for case in report["cases"]:
        reservation = case["reservation"]
        found = list(scratch.glob(f"*/{reservation}-acquired.json"))
        if len(found) != 1:
            raise ValueError("LAB_CASE_NOT_UNIQUE")
        acquired = found[0]
        state = acquired.parent
        original = state / f"{reservation}-original.json"
        identity = json.loads(original.read_bytes())
        scope = {"reservation": reservation, "operation": case["operation"], "pid": identity["pid"],
                 "callerPid": identity["callerPid"], "creationFiletime": str(identity["creationFiletime"]),
                 "activeSha256": sha256(acquired.read_bytes()).hexdigest(),
                 "originalSha256": sha256(original.read_bytes()).hexdigest()}
        with locked_state(state):
            result, records = classify(state, scope)
        expected = "RELEASE_CONFIRMED" if case["released"] else "RETAINED"
        if result["status"] != expected or result["sha256"].get("released") != case["releaseRecordSha256"]:
            raise ValueError(result)
        cases.append({"case": case["mode"], **result})
        if case["mode"] == "lost-release-reply":
            sample = scope, records

    scope, records = sample
    reservation = scope["reservation"]
    with tempfile.TemporaryDirectory(prefix="readback-", dir=scratch) as name:
        state = Path(name)
        (state / "host.lock").touch()
        for key in ("acquired", "original", "released"):
            (state / f"{reservation}-{key}.json").write_bytes(records[key])
        hold = state / "active.json"
        hold.write_bytes(records["acquired"])
        with locked_state(state):
            result, _ = classify(state, scope)
            assert result["status"] == "PARTIAL_RELEASE_ACTIVE_REMAINS"
            try:
                with locked_state(state):
                    raise AssertionError("SECOND_EXCLUSIVE_LOCK_ACQUIRED")
            except OSError as error:
                assert error.winerror == 32
        other = json.loads(records["acquired"])
        other["reservation"] = "33ceb605-40b3-4f34-8390-5ffdadabec76"
        hold.write_bytes(content(other))
        with locked_state(state):
            result, _ = classify(state, scope)
            assert result["status"] == "RELEASE_CONFIRMED" and result["otherReservationActive"]
        release = state / f"{reservation}-released.json"
        release.unlink()
        with locked_state(state):
            result, _ = classify(state, scope)
            assert result["status"] == "OUTCOME_UNCONFIRMED"
        for label, raw in (
            ("INVALID_R4_RELEASE", records["released"].replace(b'"parentExitCode": 0',b'"parentExitCode": 7')),
            ("DUPLICATE_R4_FIELD", records["released"].replace(b'"parentExitCode": 0',b'"parentExitCode": 0,"parentExitCode": 0')),
        ):
            assert raw != records["released"]
            release.write_bytes(raw)
            with locked_state(state):
                try:
                    classify(state, scope)
                except ValueError as error:
                    assert str(error) == label
                else:
                    raise AssertionError(label)
        original = state / f"{reservation}-original.json"
        original.write_bytes(records["original"]+b" ")
        with locked_state(state):
            try:
                classify(state, scope)
            except ValueError as error:
                assert str(error) == "ISSUED_SCOPE_DIGEST_MISMATCH"
            else:
                raise AssertionError("WRONG_ORIGINAL_DIGEST_ACCEPTED")

    print(json.dumps({"schema":"BKL046-BN-release-readback-v603", "cases":cases,
                      "additionalChecks":["partialRelease", "exclusiveContention", "nextReservation",
                                          "unconfirmed", "wrongExit", "duplicateField", "changedOriginal"],
                      "canonicallyRead":False,"pixInsightStarted":False,"scientificClosures":0},indent=2))

if __name__ == "__main__":
    main(*sys.argv[1:])
