"""Exercise the actual handoff controller gates without opening a service handle."""
from base64 import b64encode
from hashlib import sha256
from os import getpid
from pathlib import Path
from runpy import run_path
import json
import sys
from types import SimpleNamespace
from uuid import uuid4

here = Path(__file__).parent
sys.path[:0] = [str(here), sys.argv[1]]
control = run_path(str(here / "controller-fixture.py"))
from conferma import wire
from consegna_fixture import identity, replica_root, write_once

nonce = uuid4().hex[:24]
root = replica_root(nonce)
state = root / "state"
output = root / "service-out"
state.mkdir(parents=True)
output.mkdir()
checks = []


def reject(label, expected, attempt):
    try:
        attempt()
    except ValueError as error:
        assert str(error) == expected
        checks.append(label)
    else:
        raise AssertionError(expected)


try:
    def process(pid):
        return SimpleNamespace(pid=pid, creation=100 + pid, session=1, check=lambda: True)
    original, guardian, observer = (process(getpid() + offset) for offset in range(3))
    admitted = dict(operation=control["OPERATION"], originalParentPid=getpid(), session=1)
    authority = SimpleNamespace(original=original, read=lambda: admitted)
    public = b"fixture observer public material"
    values = dict(authority=authority, guardian=guardian, observer=observer, admitted=admitted, claim={},
                  configuration={"claimDirectory": str(root / f"BKL046-R3-QtClaim-{nonce}"),
                                 "ownerRaw": b64encode(b"fixture grant metadata").decode()},
                  record_pins={}, directory_id=identity(state, directory=True), controller_pid=getpid() + 3,
                  public={"publicKey": b64encode(public).decode(), "sha256": sha256(public).hexdigest()},
                  blob_pin="a" * 64, logon_sid="S-1-5-5-1-2")
    request = control["assemble_request"](nonce, **values)
    assert request["original"]["pid"] == getpid() and request["guardian"]["pid"] != request["observer"]["pid"]
    assert request["issuerAddress"] != request["observerAddress"]
    checks.append("bound original parent and unique endpoints")
    reject("controller cannot claim the original parent PID", "ZTF_QT_CONTROLLER_PROCESS_SCOPE",
           lambda: control["assemble_request"](nonce, **dict(values, controller_pid=getpid())))
    reject("unrelated directory identity refused", "ZTF_QT_CONTROLLER_STATE_IDENTITY",
           lambda: control["assemble_request"](nonce, **dict(values, directory_id=(0, 0, 0))))
    reject("different observer public key refused", "ZTF_QT_CONTROLLER_OBSERVER_KEY",
           lambda: control["assemble_request"](nonce, **dict(values, public={**values["public"],"sha256":"0"*64})))
    ready_id = identity(output, directory=True)
    ready = dict(nonce=nonce, service="DSGZtfR3Op"+nonce, issuerPid=12, requestSha256="b"*64, mode="signed")
    write_once(output / "ready.json", ready_id, wire(ready))
    control["wait_ready"](nonce, ready_id, ready, lambda: True)
    checks.append("readiness bound to expected issuer PID and request pin")
    reject("different ready PID refused", "ZTF_QT_CONTROLLER_READY_BINDING",
           lambda: control["wait_ready"](nonce, ready_id, dict(ready, issuerPid=13), lambda: True))
    reject("live authority loss refused before ready read", "ZTF_QT_CONTROLLER_READY_WAIT",
           lambda: control["wait_ready"](nonce, ready_id, ready, lambda: False))
    def invalid_service():
        with control["observe_issuer"]("invalid", "a" * 64, lambda: True):
            raise AssertionError("Invalid service scope passed")
    reject("invalid fixture nonce refused before accessing SCM", "ZTF_QT_CONTROLLER_SCM_SCOPE", invalid_service)
finally:
    marker = output / "ready.json"
    if marker.exists():
        marker.unlink()
    output.rmdir()
    state.rmdir()
    root.rmdir()
print(json.dumps(dict(checks=checks, scmStarted=False, guiStarted=False, nativeAdmission=False)))
