"""Enter the already authorized SCM loader with the exact installed plan and trust."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path("C:/Program Files/DSG-MARS-v13-OperatorSigner/orientation")
PIN = re.compile(r"[a-f0-9]{64}")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def read_pinned(path, pin, maximum=65536):
    need(path.resolve(strict=True) == path and PIN.fullmatch(pin), "ZTF_BOOTSTRAP_PATH")
    with path.open("rb") as stream:
        raw = stream.read(maximum+1)
    need(0 < len(raw) <= maximum and sha256(raw).hexdigest() == pin, "ZTF_BOOTSTRAP_PIN")
    return raw


def plan_trust(raw, expected):
    value = json.loads(raw)
    need(value["schema"] == "ZTF_ORIENTATION_SCM_PLAN_V1", "ZTF_BOOTSTRAP_SCHEMA")
    config = value["configuration"]
    trust = b64decode(config["trustRaw"], validate=True)
    need(config["trustSha256"] == expected and sha256(trust).hexdigest() == expected,
         "ZTF_BOOTSTRAP_TRUST")


def run(argv):
    need(len(argv) == 4 and all(PIN.fullmatch(value) for value in argv) and
         Path(__file__) == ROOT/"avvio-protetto.py" and sys.flags.isolated and
         sys.flags.no_site and sys.flags.dont_write_bytecode, "ZTF_BOOTSTRAP_SCOPE")
    loader, manifest, plan, trust = argv
    plan_trust(read_pinned(ROOT/"plan.json", plan), trust)
    source = ROOT/"carica_scm.py"
    raw = read_pinned(source, loader)
    sys.argv[:] = [str(source), manifest, plan]
    exec(compile(raw, str(source), "exec"), {"__file__":str(source), "__name__":"__main__"})


if __name__ == "__main__":
    run(sys.argv[1:])
