import ast
import base64
import json
from pathlib import Path
import runpy
from types import SimpleNamespace
from unittest.mock import patch


HERE = Path(__file__).parent


def main():
    source = HERE / "ispeziona.py"
    tree = ast.parse(source.read_bytes())
    names = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
    assert names == {"need", "pinned", "verified_scm", "read_before", "absence", "inventory"}
    ns = runpy.run_path(str(source))
    read, status = ns["read_before"], ns["verified_scm"]()
    calls = []

    def fixture_child(args, **kw):
        assert args[1:-1] == ["-NoProfile", "-NonInteractive", "-EncodedCommand"]
        command = base64.b64decode(args[-1]).decode("utf-16le")
        assert " -Mode Before " in command and " -Mode After " not in command and "Start-Service" not in command
        calls.append("Before")
        return SimpleNamespace(stdout=json.dumps({"filesVerified": 800, "canonicalUnchanged": True,
                                                 "serviceStopped": True, "started": False}).encode())

    with patch.object(ns["subprocess"], "run", fixture_child):
        assert read() == 800
    assert calls == ["Before"]
    assert ns["absence"](HERE / "ispeziona.py") is False
    assert ns["absence"](HERE / "absent-fixture.json") is True
    with patch.object(Path, "lstat", side_effect=PermissionError()):
        try:
            ns["absence"](HERE / "unavailable")
        except PermissionError:
            pass
        else:
            raise AssertionError("Inaccessible marker was considered absent")
    assert set(status.__globals__["SERVICE_CHECKS"]) == {"qtriggerinfo", "qfailure", "qfailureflag", "sdshow"}
    try:
        ns["inventory"]()
    except ValueError as exc:
        assert str(exc) == "PJSR_POSTBOOT_ADMIN"
    else:
        raise AssertionError("Test did not run in an ordinary token")
    print(json.dumps({"readBeforeChildScope": True, "inaccessibleMarkerRejected": True,
                      "allScmVerbsReadOnly": True, "ordinaryTokenRejected": True,
                      "dispatchAuthorized": False, "servicesStarted": False}, sort_keys=True))


if __name__ == "__main__":
    main()
