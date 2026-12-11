"""Verify the permit envelope and that the interactive token cannot serve it."""

import json
import os
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
broker = runpy.run_path(str(ROOT / "broker.py"))


def rejected(function, reason):
    try:
        function()
    except ValueError as error:
        if str(error) != reason:
            raise
    else:
        raise AssertionError(f"Unexpected acceptance: {reason}")


def main():
    scope = {
        "operation": broker["OPERATION"], "reservation": "abcd0000-0000-4000-8000-000000000001",
        "session": 2, "slot": 221, "request": "fixture-authorization", "nonce": "8" * 32,
        "descriptorSha256": "1" * 64, "originalParentPid": 99,
        "currentSha256": "2" * 64, "r4ManifestSha256": "3" * 64,
    }
    checked = broker["checked_scope"](scope)
    common = {key: checked[key] for key in ("operation", "reservation", "session", "slot")}
    start = {**common, "action": "START_NATIVE", "bindingSha256": "4" * 64, "entrySha256": "5" * 64}
    close = {**common, **{key: checked[key] for key in ("nonce", "request", "descriptorSha256")},
             "action": "CLOSE_NATURAL", "bindingSha256": start["bindingSha256"],
             "terminalSha256": "6" * 64, "frameSha256": "7" * 64,
             "pid": 88, "hwnd": 1234, "creationFiletime": "134455555555555555"}
    encode = broker["canonical"]
    decode = broker["decode_request"]
    assert decode(encode(start), "START_NATIVE", scope, None) == start
    assert decode(encode(close), "CLOSE_NATURAL", scope, start["bindingSha256"]) == close
    rejected(lambda: decode(encode(close), "START_NATIVE", scope, None), "DECAM_BROKER_REQUEST_SCOPE")
    rejected(lambda: decode(encode(dict(close, session=True)), "CLOSE_NATURAL", scope, start["bindingSha256"]),
             "DECAM_BROKER_REQUEST_SCOPE")
    rejected(lambda: decode(encode(dict(start, reservation="abcd0000-0000-4000-8000-000000000002")),
                            "START_NATIVE", scope, None), "DECAM_BROKER_REQUEST_SCOPE")
    rejected(lambda: decode(encode(dict(close, bindingSha256="0" * 64)),
                            "CLOSE_NATURAL", scope, start["bindingSha256"]), "DECAM_BROKER_CLOSE_PROOF")
    rejected(lambda: decode(encode(dict(close, creationFiletime=str(1 << 64))),
                            "CLOSE_NATURAL", scope, start["bindingSha256"]), "DECAM_BROKER_CLOSE_PROOF")
    rejected(lambda: decode(encode(start) + b"\n", "START_NATIVE", scope, None), "DECAM_BROKER_CANONICAL_REQUEST")
    lease = {**scope, "activeSha256": "9" * 64, "originalSha256": "a" * 64}
    assert len(broker["lease_identity"](lease, scope)) == 4
    rejected(lambda: broker["lease_identity"](dict(lease, originalParentPid=98), scope),
             "DECAM_BROKER_LEASE_SCOPE")
    ids = broker["load"](broker["IDENTITY"], "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")
    with ids["LiveProcess"](os.getpid()) as held:
        actual = held.observe()
    ordinary_scope = dict(scope, session=actual["session"])

    def forbidden(*_args):
        raise AssertionError("Interactive token reached the broker workload")

    rejected(lambda: broker["serve_operator_broker"](image_path_sha256="b" * 64,
        bridge={"facts": actual, "imageSha256": "c" * 64}, operator_sid="invalid",
        scope=ordinary_scope, enrollment_nonce=scope["nonce"], expires_ms=0, read_lease=forbidden,
        issue=forbidden, ready=forbidden, confirmed=forbidden), "DECAM_OPERATOR_TOKEN_SCOPE")
    print(json.dumps({"schema": "BKL046_DECAM_BROKER_ENVELOPE_CHECK_V1", "fixtureRefusals": 7,
                      "ordinaryTokenRejectedBeforeWorkload": True, "serviceStarted": False,
                      "admissionRequested": False}, indent=2))


if __name__ == "__main__":
    main()
