"""Verify the SCM dispatcher contract without registering or starting a service."""

import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from threading import Event
from time import time_ns


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "dispatcher.py"))
PACKAGE = runpy.run_path(str(ROOT / "collauda.py"))
CONTROL = runpy.run_path(str(ROOT / "controllo.py"))


def refuse(attempt, expected):
    try:
        attempt()
    except ValueError as error:
        assert str(error) == expected, str(error)
    else:
        raise AssertionError(expected)


def main():
    cmd = API["image_path"]("a" * 64, "b" * 64)
    assert cmd.endswith(" " + "a" * 64 + " " + "b" * 64)
    refuse(lambda: API["image_path"]('" -x', "b" * 64), "DECAM_SCM_DISPATCH_PINS")
    refuse(lambda: API["main"]("a" * 64, "b" * 64), "DECAM_SCM_DISPATCH_INSTALLATION")
    stop = Event()
    ready, confirm, finish = API["sequence"](stop)
    refuse(lambda: ready("CLOSE_NATURAL"), "DECAM_SCM_DISPATCH_READY")
    ready("START_NATIVE")
    refuse(lambda: ready("START_NATIVE"), "DECAM_SCM_DISPATCH_READY")
    refuse(lambda: finish(["START_NATIVE"]), "DECAM_SCM_DISPATCH_INCOMPLETE")
    confirm("START_NATIVE")
    ready("CLOSE_NATURAL")
    confirm("CLOSE_NATURAL")
    finish(["START_NATIVE", "CLOSE_NATURAL"])
    stop.set()
    refuse(lambda: API["workload"](stop, installation=ROOT, request_pin="", handoff_pin="",
                                  image_pin="", control={}), "DECAM_SCM_DISPATCH_STOP")

    with TemporaryDirectory(prefix="decam-scm-dispatch-r2-") as work:
        base = Path(work)
        runtime = base / "runtime"
        requests = base / "requests"
        runtime.mkdir()
        requests.mkdir()
        expected = PACKAGE["unpack"](runtime)
        assert CONTROL["load_manifest"](runtime) == expected
        (requests / "handoff.json").write_bytes(b"{}")
        (requests / "job.json").write_bytes(b"{}")
        refuse(lambda: API["workload"](Event(), installation=base, request_pin="a" * 64, handoff_pin="b" * 64,
                                      image_pin="c" * 64, control=CONTROL), "DECAM_SCM_DISPATCH_HANDOFF_PIN")
        pin = CONTROL["digest"](b"{}")
        refuse(lambda: API["workload"](Event(), installation=base, request_pin="a" * 64, handoff_pin=pin,
                                      image_pin="c" * 64, control=CONTROL), "DECAM_SCM_DISPATCH_HANDOFF")

    now = time_ns() // 1_000_000
    r4 = {"operation": "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001",
          "reservation": "00000000-0000-4000-8000-000000000033", "activeSha256": "a" * 64}
    job = {**r4, "acquisitionSha256": "b" * 64, "handoffSha256": "c" * 64,
           "notBeforeMs": now - 1000, "expiresAtMs": now + 10000}
    CONTROL["match_live"](job, r4, r4, "b" * 64, "c" * 64)
    refuse(lambda: CONTROL["match_live"](job, r4, r4, "b" * 64, "d" * 64), "DECAM_SCM_JOB_R4_DRIFT")
    print(json.dumps({"installedPathRequired": True, "brokerOrderChecked": True, "stoppedBeforeDispatch": True,
                      "actualExtractedRuntimeVerified": True, "handoffPinAndStructureRequired": True,
                      "signedJobBoundToHandoff": True, "installedScmActivationObserved": False,
                      "canonicalAdmissionRequested": False, "pixInsightStarted": False}, indent=2))


if __name__ == "__main__":
    main()
