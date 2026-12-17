"""One-shot SCM dispatcher for the protected DECam V4 broker."""

from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent
INSTALL = Path("C:/ProgramData/DSG-DECam-V4/operativo-r5")
PYTHON = Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_PIN = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
SCM = PYTHON.parent.parent / "service_scm.py"
SCM_PIN = "853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332"
CONTROL_PIN = "cf99e666c213c38a161175e206611c73bed751d1b392d1e47390f42a6deaf9c9"
TOKEN = "BKL046-MARS-DECam-Token-Operatore-V4-20261210/token_operatore.py"
TOKEN_PIN = "d41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2"
LEASE = "BKL046-MARS-DECam-Lettore-Prova-Grafica-V4-20261210/lettore.py"
LEASE_PIN = "6149263963a380e97a54efb6ad2b4d5725601b5ac28c3b7b3559e0e22ab5921e"
INGRESS_PIN = "1d2438067c9afb6f2a82f56473e90bc285f8386feb8282bb6c481dca48339eb1"
RECIPROCAL_PIN = "65325b845942c66e87740f99aeb6e243d9e980362bd0b6e35e5b55c54676fa0f"
NAME = "DSGDecamV4Operator"
HANDOFF_FIELDS = {"scope", "fd3", "callerPid", "callerFiletime", "bridge", "observer",
                  "operatorSid", "usage", "acquisitionSha256"}
HASH = re.compile("[0-9a-f]{64}")
SID = re.compile(r"S-1-5-21-(?:[0-9]+-){3}[0-9]+")
ACTIONS = ("START_NATIVE", "CLOSE_NATURAL")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def valid_pin(value):
    return type(value) is str and bool(HASH.fullmatch(value))


def load(path, expected):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == expected, "DECAM_SCM_DISPATCH_CODE")
    module = {"__name__": "pinned_dispatch_dependency", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), module)
    return module


def image_path(request_pin, handoff_pin):
    need(valid_pin(request_pin) and valid_pin(handoff_pin), "DECAM_SCM_DISPATCH_PINS")
    return f'"{PYTHON}" -I -S -B "{INSTALL / "dispatcher.py"}" {request_pin} {handoff_pin}'


def check_handoff(value):
    need(type(value) is dict and set(value) == HANDOFF_FIELDS
         and all(type(value[key]) is dict for key in ("scope", "fd3", "bridge", "observer", "usage"))
         and type(value["callerPid"]) is int and 0 < value["callerPid"] <= 0xffffffff
         and type(value["callerFiletime"]) is str and re.fullmatch("[1-9][0-9]{0,19}", value["callerFiletime"])
         and type(value["operatorSid"]) is str and SID.fullmatch(value["operatorSid"])
         and valid_pin(value["acquisitionSha256"]), "DECAM_SCM_DISPATCH_HANDOFF")
    return value


def sequence(stop):
    opened, acknowledged = [], []

    def ready(action):
        need(not stop.is_set() and len(opened) == len(acknowledged) < len(ACTIONS)
             and action == ACTIONS[len(opened)], "DECAM_SCM_DISPATCH_READY")
        opened.append(action)

    def confirmed(action):
        need(not stop.is_set() and len(opened) == len(acknowledged) + 1 and opened[-1] == action,
             "DECAM_SCM_DISPATCH_ACK")
        acknowledged.append(action)

    def finish(result):
        need(result == acknowledged == list(ACTIONS) and not stop.is_set(), "DECAM_SCM_DISPATCH_INCOMPLETE")

    return ready, confirmed, finish


def workload(stop, *, installation, request_pin, handoff_pin, image_pin, control):
    need(not stop.is_set(), "DECAM_SCM_DISPATCH_STOP")
    root = installation / "runtime"
    manifest = control["load_manifest"](root)
    files = installation / "requests"
    handoff = files / "handoff.json"
    request = files / "job.json"
    need(handoff.resolve(strict=True) == handoff and request.resolve(strict=True) == request,
         "DECAM_SCM_DISPATCH_REQUEST_PATH")
    raw, handoff_identity = control["stable"](handoff, 32768)
    need(control["digest"](raw) == handoff_pin, "DECAM_SCM_DISPATCH_HANDOFF_PIN")
    live = check_handoff(json.loads(raw, object_pairs_hook=control["unique"]))
    r4 = load(root / LEASE, LEASE_PIN)
    with ExitStack() as stack:
        observe = stack.enter_context(r4["canonical_lease"](
            scope=live["scope"], fd3=live["fd3"], caller_pid=live["callerPid"], caller_filetime=live["callerFiletime"],
        ))
        lease_before = observe()
        scoped = control["verify"](root, request, request_pin, read_lease=observe,
                                   acquisition_sha256=live["acquisitionSha256"], handoff_sha256=handoff_pin,
                                   dispatcher_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
        need(scoped["entry"] == manifest["entry"] and control["stable"](handoff, 32768) == (raw, handoff_identity)
             and not stop.is_set(), "DECAM_SCM_DISPATCH_HANDOFF_DRIFT")
        operation = load(root / scoped["entry"], INGRESS_PIN)
        reciprocal = load(installation / "reciproco.py", RECIPROCAL_PIN)
        token = load(root / TOKEN, TOKEN_PIN)

        def keep_live():
            need(not stop.is_set() and control["stable"](handoff, 32768) == (raw, handoff_identity),
                 "DECAM_SCM_DISPATCH_HANDOFF_DRIFT")
            lease = observe()
            need(lease == lease_before, "DECAM_SCM_DISPATCH_LEASE_DRIFT")
            return lease

        reciprocal["grant_observer"](installation, token, image_pin, live["operatorSid"], keep_live)
        keep_live()
        ready, confirmed, finish = sequence(stop)
        result = operation["serve"](
            configuration=scoped["configuration"], observer=live["observer"], usage=live["usage"],
            acquisition_sha256=live["acquisitionSha256"], fd3=live["fd3"], caller_pid=live["callerPid"],
            caller_filetime=live["callerFiletime"], image_path_sha256=image_pin, bridge=live["bridge"],
            operator_sid=live["operatorSid"], scope=live["scope"], enrollment_nonce=scoped["job"]["sessionNonce"],
            expires_ms=scoped["job"]["expiresAtMs"], ready=ready, confirmed=confirmed,
        )
        finish(result)
    stop.set()


def main(request_pin, handoff_pin):
    cmd = image_path(request_pin, handoff_pin)
    need(ROOT == INSTALL and Path(sys.executable) == PYTHON, "DECAM_SCM_DISPATCH_INSTALLATION")
    with PYTHON.open("rb") as source:
        need(file_digest(source, "sha256").hexdigest() == PYTHON_PIN, "DECAM_SCM_DISPATCH_PYTHON")
    token = load(INSTALL / "runtime" / TOKEN, TOKEN_PIN)
    token["require_current_token"]()
    service = load(SCM, SCM_PIN)
    service["NAME"] = NAME
    expected_image = sha256(cmd.encode("utf-8")).hexdigest()

    def prepare():
        control = load(INSTALL / "controllo.py", CONTROL_PIN)
        return lambda stop: workload(stop, installation=INSTALL, request_pin=request_pin, handoff_pin=handoff_pin,
                                     image_pin=expected_image, control=control)

    return service["dispatch"](prepare)


if __name__ == "__main__":
    need(len(sys.argv) == 3, "DECAM_SCM_DISPATCH_ARGUMENTS")
    raise SystemExit(main(*sys.argv[1:]))
