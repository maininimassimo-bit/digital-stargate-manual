"""Verify the observer peer frame and a real isolated listener in the interactive session."""
from pathlib import Path
from runpy import run_path
import json
import subprocess
import sys
from uuid import uuid4

here = Path(__file__).parent
sys.path[:0] = [str(here), sys.argv[1]]
stage = run_path(str(here / "osservatore-fixture-scm.py"))
nonce = uuid4().hex[:24]
frame = dict(nonce=nonce, imageSha256="b" * 64, issuer=dict(pid=20, creation=9000, session=0))
assert stage["parse_peer"](frame, nonce) == frame["issuer"]
tests = ["exact peer frame accepted"]
for label, change in (
    ("other nonce refused", {"nonce": "d" * 24}),
    ("unknown fields refused", {"extra": True}),
    ("wrong pin refused", {"imageSha256": "short"}),
    ("interactive issuer refused", {"issuer": {**frame["issuer"], "session": 1}}),
    ("boolean PID refused", {"issuer": {**frame["issuer"], "pid": True}}),
):
    try:
        stage["parse_peer"]({**frame, **change}, nonce)
    except ValueError as error:
        assert str(error).startswith("ZTF_QT_OBSERVER_PEER_")
        tests.append(label)
    else:
        raise AssertionError(label)
sid = subprocess.check_output([r"C:\Windows\System32\whoami.exe", "/logonid"], text=True).strip()
with stage["listener"](nonce, sid):
    tests.append("restricted named pipe listens before receiving the issuer identity")
print(json.dumps(dict(checks=tests, scmStarted=False, guiStarted=False, nativeAdmission=False)))
