"""Verify the SCM observer against the installed stopped service and fixtures."""

from contextlib import contextmanager
import json
from pathlib import Path
import runpy


ROOT = Path(__file__).resolve().parent
module = runpy.run_path(str(ROOT / "scm.py"))


def rejected(function, reason):
    try:
        function()
    except ValueError as error:
        if str(error) != reason:
            raise
    else:
        raise AssertionError(f"Unexpected acceptance: {reason}")


def main():
    with module["opened"]() as service:
        observed = module["snapshot"](service)
        if observed != module["snapshot"](service):
            raise ValueError("SCM changed during the readback")
    if observed["state"] != 1 or observed["pid"] != 0:
        raise ValueError("Expected the installed service to remain stopped")
    pin = "2" * 64
    pid = 1234
    verify = module["verify"]
    candidate = dict(observed, imagePathSha256=pin, state=4, pid=pid)
    verify(candidate, pin, pid)
    rejected(lambda: verify(observed, pin, pid), "DECAM_SCM_COMMISSIONING_ONLY")
    for field, altered in (("imagePathSha256", "9" * 64), ("startMode", 2), ("sidType", 1),
                           ("account", "LocalSystem"), ("runtimeType", 32)):
        rejected(lambda: verify(dict(candidate, **{field: altered}), pin, pid), "DECAM_SCM_CONFIGURATION")
    for field, altered in (("state", 1), ("pid", pid + 1), ("serviceError", 5)):
        rejected(lambda: verify(dict(candidate, **{field: altered}), pin, pid), "DECAM_SCM_RUNNING_PROCESS")

    @contextmanager
    def held():
        yield object()

    frames = iter([candidate, candidate, dict(candidate, pid=pid + 1)])
    retain = module["retain"]
    retain.__wrapped__.__globals__.update(opened=held, snapshot=lambda _handle: next(frames))
    with retain(pin, pid) as check:
        check()
        rejected(check, "DECAM_SCM_RUNNING_PROCESS")
    print(json.dumps({"schema": "BKL046_DECAM_SCM_PEER_QUALIFICATION_V1",
                      "observedService": observed, "actualReadbackTwice": True,
                      "fixtureRefusals": 10, "pidDriftRejected": True, "serviceStarted": False,
                      "productionQualified": False, "admissionRequested": False}, indent=2))


if __name__ == "__main__":
    main()
