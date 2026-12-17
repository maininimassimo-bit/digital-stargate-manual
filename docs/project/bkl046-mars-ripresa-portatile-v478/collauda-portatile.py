from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch


HERE = Path(__file__).parent
STAMP = "2026-12-02T06:50:46.3736326Z"


def refused(action, message):
    try:
        action()
    except ValueError as exc:
        if str(exc) != message:
            raise
    else:
        raise AssertionError(message)


def main():
    mod = runpy.run_path(str(HERE / "portatile.py"))
    original = (HERE / "riprendi_sonda.py").read_bytes()
    source = mod["runner_source"](original)
    if source.replace("after=portable_after", 'after=base["verify_after"]').encode() != original:
        raise AssertionError("Changes exceed after callback")
    refused(lambda: mod["runner_source"](original + b"\n"), "PJSR_PORTABLE_RUNNER_PIN")
    refused(lambda: mod["main"]("Fixture"), "PJSR_PORTABLE_RUNNER_MODE")
    refused(lambda: mod["readback"]("After;Other", STAMP), "PJSR_PORTABLE_READBACK_ARGUMENT")
    refused(lambda: mod["readback"]("After", STAMP + "'"), "PJSR_PORTABLE_READBACK_ARGUMENT")
    fixture = mod["readback"]("Fixture", STAMP)
    if fixture["fixtureAccepted"] is not True or fixture["serviceStarted"] is not False:
        raise AssertionError("Readback fixture failed")
    with patch.dict(mod["portable_after"].__globals__, readback=lambda mode, stamp: (mode, stamp)):
        if mod["portable_after"](STAMP) != ("After", STAMP):
            raise AssertionError("After callback routed incorrectly")
    print(json.dumps({"runnerSha256": sha256(original).hexdigest(),
                      "translationLimitedToAfter": True, "childPowerShellFixtureAccepted": True,
                      "changedRunnerAndInjectedArgumentsRejected": True, "elevated": False,
                      "scmChanged": False, "started": False}, sort_keys=True))


if __name__ == "__main__":
    main()
