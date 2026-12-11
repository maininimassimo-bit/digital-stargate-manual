"""Verify that the production entry rejects caller material and an ordinary token."""

import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "ingresso.py"))


def refuse(attempt, expected):
    try:
        attempt()
    except ValueError as error:
        assert str(error) == expected, str(error)
    else:
        raise AssertionError(expected)


def main():
    lookups = dict.fromkeys(("claim", "window", "windowChallenge", "consume"), lambda *args: None)
    options = dict(configuration={"chain": {}}, fd3={}, caller_pid=0, caller_filetime="",
                   image_path_sha256="b" * 64, bridge={}, operator_sid="", scope={},
                   enrollment_nonce="", expires_ms=0, ready=None, confirmed=None)
    refuse(lambda: API["serve"](lookups={**lookups, "startMaterial": lambda: None}, **options),
           "DECAM_START_INGRESS_LOOKUPS")
    refuse(lambda: API["serve"](lookups=lookups, **options), "DECAM_OPERATOR_TOKEN_SCOPE")

    channel = API["load"]("BKL046-MARS-DECam-Canale-Firmatario-V4-20261210/collega.py",
                          "c0aa081bc127afc25ccdce047d1eb644f4f0b73cb813467bbc19b930d63b5b76")
    chain = {key: "eA==" for key in ("trustRaw", "subjectRaw", "arbRaw", "rqRaw", "enrollmentRaw", "ownerRaw")}
    chain["preparedScope"] = dict.fromkeys(API["SCOPE_FIELDS"], "fixture")
    called = []

    def service():
        called.append("service")
        return True

    callbacks = {**lookups, "service": service, "lease": lambda: called.append("lease"),
                 "startMaterial": lambda: called.append("material")}
    configuration = {"chain": chain, "root": str(ROOT), "trustObservation": {"status": "ATTESTED"}}

    def worker():
        with channel["worker_at"](API["WORKER"], API["WORKER_SHA"], configuration, callbacks):
            raise AssertionError("Unexpected worker startup")

    refuse(worker, "DECAM_SIGNER_FRAME_OR_EOF")
    assert called == ["service"]
    print(json.dumps({"callerMaterialOverrideRejected": True, "brokerOrdinaryTokenRejected": True,
                      "workerOrdinaryTokenRejected": True, "workerMaterialCallbackCalled": False}, indent=2))


if __name__ == "__main__":
    main()
