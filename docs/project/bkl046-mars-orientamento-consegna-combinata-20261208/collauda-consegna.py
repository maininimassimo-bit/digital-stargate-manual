"""Exercise the actual handoff reader/writer on DSG-Shared without registering a service."""
from hashlib import sha256
from pathlib import Path
import sys
from uuid import uuid4

here = Path(__file__).parent
sys.path[:0] = [str(here), sys.argv[1]]
from consegna_fixture import decode, identity, publish, read, replica_root, serialize
from runpy import run_path

worker = run_path(str(here / "worker-qt-scm.py"))
nonce = uuid4().hex[:24]
service = "DSGZtfR3Op" + nonce
root = replica_root(nonce)
pending = root / "pending"
pending.mkdir(parents=True)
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
    binding = identity(pending, directory=True)
    data = {"state": str(root / "state"), "note": "fixture public data"}
    pin = publish(nonce, "signed", data, binding)
    actual = read(nonce, pin, binding)
    assert actual["request"] == data and actual["mode"] == "signed"
    checks.append("exclusive handoff readback on physical K via O")
    reject("duplicate publication refused", "ZTF_QT_HANDOFF_EXISTS",
           lambda: publish(nonce, "signed", data, binding))
    assert read(nonce, pin, binding) == actual and sorted(path.name for path in pending.iterdir()) == ["request.json"]
    checks.append("original bytes preserved after collision")
    reject("wrong pinned digest refused", "ZTF_QT_HANDOFF_PIN",
           lambda: read(nonce, "0" * 64, binding))
    reject("different physical directory id refused", "ZTF_QT_HANDOFF_DIRECTORY",
           lambda: read(nonce, pin, (0, 0, 0)))
    reject("canonical state refused", "ZTF_QT_HANDOFF_STATE",
           lambda: serialize(nonce, "signed", dict(state="K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")))
    altered = (pending / "request.json").read_bytes() + b"\n"
    reject("noncanonical equivalent frame refused", "ZTF_QT_HANDOFF_ENVELOPE",
           lambda: decode(altered, nonce, sha256(altered).hexdigest()))
    reject("unknown test mode refused", "ZTF_QT_HANDOFF_MODE", lambda: serialize(nonce, "production", data))
    args = [nonce, service, pin, "1", "2", "3", "4", "5", "6"]
    assert worker["launch_args"](args) == (nonce, service, pin, (1, 2, 3), (4, 5, 6))
    checks.append("sealed launcher arguments parsed")
    reject("canonical service launch rejected", "ZTF_QT_SCM_LAUNCH_SCOPE",
           lambda: worker["launch_args"]([nonce, "DSGMarsV13Operator", *args[2:]]))
    reject("direct worker start outside sealed lab rejected", "ZTF_QT_SCM_PROTECTED_ENTRY",
           lambda: worker["run"](args))
finally:
    request = pending / "request.json"
    if request.exists():
        request.unlink()
    pending.rmdir()
    root.rmdir()

import json
print(json.dumps(dict(checks=checks, scmStarted=False, pixInsightStarted=False, admissionRequested=False)))
