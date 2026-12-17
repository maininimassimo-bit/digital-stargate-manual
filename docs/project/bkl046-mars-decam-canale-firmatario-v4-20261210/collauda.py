"""Verify the subprocess channel using test credentials only."""

import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "collega.py"))
FIXTURE = ROOT / "fixture.cjs"
FIXTURE_SHA = "b93dbb163606257027caaeae7ca5770579fc2d4f444fc0c6ea4b626989e42552"
START = {"action": "START_NATIVE", "reservation": "replica", "bindingSha256": "a" * 64}
CLOSE = {**START, "action": "CLOSE_NATURAL", "pid": 42}


def configuration(status):
    return {
        "root": str(ROOT),
        "chain": {key: "eA==" for key in ("trustRaw", "subjectRaw", "arbRaw", "rqRaw", "enrollmentRaw", "ownerRaw")},
        "trustObservation": {"status": status},
    }


def observations(calls):
    def observe(verb, reply):
        def result(*args):
            calls.append((verb, args))
            return reply
        return result

    return {
        "service": observe("service", True),
        "claim": observe("claim", {"active": True}),
        "lease": observe("lease", {"reservation": START["reservation"]}),
        "startMaterial": observe("startMaterial", {"binding": START["bindingSha256"]}),
        "window": observe("window", {"pid": CLOSE["pid"]}),
        "windowChallenge": observe("windowChallenge", "b2JzZXJ2ZWQ="),
        "consume": observe("consume", {"consumed": True}),
    }


def require_error(operation, expected):
    try:
        operation()
    except ValueError as error:
        assert str(error) == expected, str(error)
    else:
        raise AssertionError(expected)


def main():
    calls = []
    with API["worker_at"](FIXTURE, FIXTURE_SHA, configuration("FIXTURE"), observations(calls)) as issue:
        assert json.loads(issue(START))["body"] == START
        assert json.loads(issue(CLOSE))["body"] == CLOSE

    assert [verb for verb, _ in calls] == [
        "service", "claim", "lease", "startMaterial", "consume",
        "claim", "lease", "window", "windowChallenge", "consume",
    ]
    assert calls[-2] == ("windowChallenge", ({"pid": CLOSE["pid"]},))

    for mode, reason in (("ALTERED_PERMIT", "DECAM_SIGNER_PERMIT_REQUEST"),
                         ("REPEATED_CONSUME", "DECAM_SIGNER_CONSUME_REPEATED")):
        calls = []

        def reject():
            with API["worker_at"](FIXTURE, FIXTURE_SHA, configuration(mode), observations(calls)) as issue:
                try:
                    issue(START)
                except ValueError:
                    require_error(lambda: issue(START), "DECAM_SIGNER_FENCED")
                    raise
        require_error(reject, reason)
        assert sum(verb == "consume" for verb, _ in calls) == 1

    calls = []

    def reject_worker():
        with API["open_signer"](configuration("ATTESTED"), observations(calls)):
            raise AssertionError("The ordinary token reached the signer")

    require_error(reject_worker, "DECAM_SIGNER_FRAME_OR_EOF")
    assert calls == [("service", ())]
    callbacks = observations([])
    del callbacks["service"]
    require_error(lambda: API["serve_with_protected_worker"](
        configuration=configuration("ATTESTED"), lookups=callbacks,
        image_path_sha256="b" * 64, bridge={}, operator_sid="", scope={},
        enrollment_nonce="", expires_ms=0, ready=None, confirmed=None,
    ), "DECAM_OPERATOR_TOKEN_SCOPE")

    print(json.dumps({
        "actionsVerified": ["START_NATIVE", "CLOSE_NATURAL"],
        "alteredPermitRejectedAndFenced": True,
        "duplicateConsumptionRejectedAndFenced": True,
        "ordinaryTokenDeniedByWorkerAndBroker": True,
        "productionVaultOpened": False,
        "r4AdmissionRequested": False,
        "pixInsightStarted": False,
    }, indent=2))


if __name__ == "__main__":
    main()
