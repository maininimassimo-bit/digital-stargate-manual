"""Verify the frozen runtime and refusal of an unattested SCM request."""

import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from time import time_ns


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "controllo.py"))


def refuse(attempt, expected):
    try:
        attempt()
    except ValueError as error:
        assert str(error) == expected, str(error)
    else:
        raise AssertionError(expected)


def main():
    test = ROOT.parent / "BKL046-MARS-DECam-Pacchetto-Operativo-V4-20261210/collauda.py"
    assert API["digest"](test.read_bytes()) == "7d799d88c2467b1df6bc876a703882d5d709f2f197f6e78d347aa8212ecfaca0"
    archive = runpy.run_path(str(test))
    with TemporaryDirectory(prefix="decam-scm-contract-") as work:
        base = Path(work)
        runtime = base / "runtime"
        runtime.mkdir()
        manifest = archive["unpack"](runtime)
        (runtime / "manifest.json").write_bytes((test.parent / "manifest-runtime.json").read_bytes())
        assert API["load_manifest"](runtime) == manifest
        job_file = base / "job.json"
        trust = "fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906"
        request = {"chain": {"trustSha256": trust}, "trustObservation": {"status": "PENDING_OWNER_ATTESTATION"},
                   "job": "eA=="}
        job_file.write_text(json.dumps(request), encoding="utf-8")
        known = API["digest"](job_file.read_bytes())
        lease = {"operation": "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001",
                 "reservation": "00000000-0000-4000-8000-000000000022", "activeSha256": "a" * 64}

        def verify(pin):
            return API["verify"](runtime, job_file, pin, read_lease=lambda: lease, acquisition_sha256="b" * 64)

        refuse(lambda: verify("0" * 64), "DECAM_SCM_INPUT_PIN")
        refuse(lambda: verify(known), "DECAM_SCM_JOB_ATTESTATION")
        candidate = runtime.joinpath(*manifest["entry"].split("/"))
        raw = candidate.read_bytes()
        candidate.write_bytes(b"x" + raw[1:])
        refuse(lambda: verify(known), "DECAM_SCM_RUNTIME_FILE_PIN")

    now = time_ns() // 1_000_000
    job = {**lease, "acquisitionSha256": "b" * 64, "notBeforeMs": now - 1000, "expiresAtMs": now + 10000}
    API["match_live"](job, lease, lease, "b" * 64)
    refuse(lambda: API["match_live"](job, lease, {**lease, "activeSha256": "c" * 64}, "b" * 64),
           "DECAM_SCM_JOB_R4_DRIFT")
    refuse(lambda: API["match_live"](job, lease, lease, "x" * 64), "DECAM_SCM_JOB_R4_DRIFT")
    print(json.dumps({"actualExtractedRuntimeVerified": True, "tamperedRuntimeRefused": True,
                      "requestDigestRequired": True, "unattestedProductionRequestRefused": True,
                      "changedR4OrAcquisitionRefused": True, "serviceDispatched": False,
                      "canonicalAdmissionRequested": False, "pixInsightStarted": False}, indent=2))


if __name__ == "__main__":
    main()
