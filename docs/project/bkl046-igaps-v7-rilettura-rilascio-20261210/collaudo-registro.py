"""Verify the frozen R4 receipt reader against isolated in-memory records."""

from hashlib import sha256
import json
from pathlib import Path
import runpy


SOURCE = Path("O:/BKL046-IGAPS-candidata-revisione-v6/build-a")
PINS = {
    "release_readback.py": "ceddcd8430bc1560558ff3be5be509726938c04820772b79b4b3a46700c6fa31",
    "r4_release.py": "24b49998855814813afe0494027bbd99f87bf8e75c9b952e9da6a09437d270f5",
}


def digest(raw):
    return sha256(raw).hexdigest()


def pack(record):
    return json.dumps(record, sort_keys=True).encode()


def main():
    for leaf, pin in PINS.items():
        if digest((SOURCE / leaf).read_bytes()) != pin:
            raise ValueError(f"Frozen readback source differs: {leaf}")
    from types import SimpleNamespace

    readback = runpy.run_path(str(SOURCE / "release_readback.py"))
    protocol = SimpleNamespace(**runpy.run_path(str(SOURCE / "r4_release.py")))
    operation = readback["OPERATION"]
    token = "649cace1-3343-4c89-8867-56af16c5a219"
    acquired = {"protocol": "DSG_PI_SERIAL_V1", "milestone": "BKL-046", "operation": operation,
                "reservation": token, "coordinatorPid": 12, "startedUTC": "2026-01-01T00:00:00Z"}
    original = {"pid": 31, "callerPid": 21, "creationFiletime": 134420010000000000}
    released = {**acquired, "parentExitCode": 0, "releasedUTC": "2026-01-01T00:00:01Z"}
    ACQUIRED, ORIGINAL, RELEASED = [f"{token}-{kind}.json" for kind in ("acquired", "original", "released")]
    records = {ACQUIRED: pack(acquired), ORIGINAL: pack(original), RELEASED: pack(released)}
    request = {"operation": operation, "reservation": token, "guardianPid": 12, "parentPid": 31,
               "operatorPid": 21, "parentCreationFiletime": str(original["creationFiletime"]),
               "acquiredSha256": digest(records[ACQUIRED]), "originalSha256": digest(records[ORIGINAL])}

    def observed(items):
        def stable(leaf, limit):
            if leaf.name not in items:
                raise FileNotFoundError(leaf.name)
            raw = items[leaf.name]
            assert len(raw) <= limit
            return (raw, leaf.name)

        return readback["verify"](request, Path("isolated-fixture"), stable,
                                  protocol.reconcile_released, protocol)

    result = observed(records)
    assert result["releaseSha256"] == digest(records[RELEASED]) and result["reservation"] == token
    negatives = {
        "target-still-active": ({**records, "active.json": records[ACQUIRED]}, ValueError),
        "release-missing": ({ACQUIRED: records[ACQUIRED], ORIGINAL: records[ORIGINAL]}, FileNotFoundError),
        "original-identity-changed": ({**records, ORIGINAL: pack(dict(original, callerPid=22))}, ValueError),
        "nonzero-parent-exit": ({**records, RELEASED: pack(dict(released, parentExitCode=1))}, ValueError),
    }
    for label, (items, expected) in negatives.items():
        try:
            observed(items)
        except expected:
            continue
        raise AssertionError(f"Unexpected acceptance: {label}")
    print(json.dumps({"schema": "BKL046_IGAPS_RELEASE_CANONICAL_RECEIPT_FIXTURE_V1",
                      "qualifiedFixture": True, "refused": list(negatives),
                      "realCoordinatorTouched": False, "nativeExecutions": 0}, indent=2))


if __name__ == "__main__":
    main()
