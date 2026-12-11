"""Park the real observer, then attach it to the verified SCM process."""

from base64 import b64decode
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from time import time_ns
from types import ModuleType


ROOT = Path(__file__).resolve().parent
CHANNEL = ROOT.parent / "BKL046-MARS-DECam-Osservatore-Differito-V4-20261210"
TOKEN = Path("C:/ProgramData/DSG-DECam-V4/code/custodia_dpapi.py")
SCM = ROOT.parent / "BKL046-MARS-DECam-Legame-SCM-V4-20261210/scm.py"
ACCESS = ROOT.parent / "BKL046-MARS-DECam-Accesso-Launcher-SCM-V4-20261210/accesso.py"
HASH = re.compile("[0-9a-f]{64}")
SID = re.compile(r"S-1-5-21-(?:[0-9]+-){3}[0-9]+")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def load(path, pin, scope=None):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == pin, "DECAM_PARK_OBSERVER_DEPENDENCY")
    if scope is None:
        scope = {"__name__": "pinned_dependency"}
    scope["__file__"] = str(path)
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def receive(fields):
    raw = sys.stdin.buffer.readline(16385)
    need(0 < len(raw) <= 16384 and raw.endswith(b"\n"), "DECAM_PARK_OBSERVER_FRAME")
    row = json.loads(raw)
    need(type(row) is dict and set(row) == fields, "DECAM_PARK_OBSERVER_FIELDS")
    return row


def send(**row):
    print(json.dumps(row, ensure_ascii=True, separators=(",", ":"), allow_nan=False), flush=True)


def run(fixture=False):
    broker = ModuleType("broker_pipe")
    load(CHANNEL / "broker_pipe.py", "803dcd327dbd1f4835484e1107d55ab5ef7b2ef1dc554e624b41009af27c2b9c",
         broker.__dict__)
    sys.modules[broker.__name__] = broker
    link = load(CHANNEL / "canale.py", "1a82dacbacf0f0dd24dd0ca1b56c952ab4694291689568fe1cae84b1a50ade75")
    token = load(TOKEN, "eaab417a9b3a6d2bd3164d6d7e3236c9ca25deeb197ed5cba0c7fa265b77d49f")
    pre = receive({"parent", "scope", "nonce", "expiresAtMs", "observerSid"})
    parent = pre["parent"]
    scope = pre["scope"]
    sid = pre["observerSid"]
    nonce, expires = pre["nonce"], pre["expiresAtMs"]
    now = time_ns() // 1_000_000
    need(parent["facts"]["pid"] == os.getppid() and parent["facts"]["session"] == scope["session"] > 0
         and scope["operation"] == link["OPERATION"] and type(expires) is int and now < expires <= now + 86_400_000
         and re.fullmatch("[0-9a-f]{32}", nonce) and SID.fullmatch(sid) and sid == token["current_sid"](),
         "DECAM_PARK_OBSERVER_SCOPE")
    process = link["LiveProcess"]
    with ExitStack() as held:
        launcher = held.enter_context(process(os.getppid()))
        current = held.enter_context(process(os.getpid()))
        link["check_process"](launcher, parent, verify_image=True)
        facts = current.observe()
        need(facts["session"] == scope["session"]
             and int(facts["creationFiletime"]) >= int(parent["facts"]["creationFiletime"]),
             "DECAM_PARK_OBSERVER_PARENT")
        access = load(ACCESS, "b822b765b1f6da1b433a1cebd47b86e2c0805df2663c5df0e6eb0da4a3ec9648")
        access["grant_query_and_wait"]({key: facts[key] for key in ("pid", "session", "creationFiletime")})
        observer = {"facts": facts, "imageSha256": link["image_digest"](Path(facts["exe"]))}
        send(status="PARKED", identity=observer)
        binding = receive({"service", "scmImagePathSha256"})
        service, pin = binding["service"], binding["scmImagePathSha256"]
        scm_check = lambda: None
        if fixture:
            need(pin is None, "DECAM_PARK_OBSERVER_FIXTURE_BIND")
        else:
            need(type(pin) is str and HASH.fullmatch(pin), "DECAM_PARK_OBSERVER_SCM_PIN")
            scm = load(SCM, "4efac1c8bd4a7bfafab11f372f9d50a8204306828ca423dcbd25c5008a1b3fc0")
            scm_check = held.enter_context(scm["retain"](pin, service["facts"]["pid"]))
        service_process = held.enter_context(process(service["facts"]["pid"]))
        need(service["facts"]["pid"] not in (os.getpid(), os.getppid())
             and int(service["facts"]["creationFiletime"]) > int(facts["creationFiletime"]),
             "DECAM_PARK_OBSERVER_SERVICE_ID")
        link["check_process"](service_process, service, verify_image=True)

        def live():
            scm_check()
            link["check_process"](launcher, parent)
            link["check_process"](service_process, service)

        def local():
            live()
            send(status="READ_LOCAL_SCOPE")
            return receive({"localScope"})["localScope"]

        def sign(challenge):
            live()
            send(status="CHALLENGE", challenge=challenge)
            reply = b64decode(receive({"signed"})["signed"], validate=True)
            need(0 < len(reply) <= 4096, "DECAM_PARK_OBSERVER_SIGNED_SIZE")
            live()
            return reply

        def ready(index):
            live()
            send(status="READY", index=index)

        endpoint = broker.address + ("-fixture-" if fixture else "-") + nonce
        link["serve_observer"](endpoint, enrollment_nonce=nonce, scope=scope, observer=observer,
                               service=service, observer_sid=sid,
                               service_sid=sid if fixture else access["OPERATOR_SID"],
                               enrollment_expires=expires, respond=sign, ready=ready, read_scope=local, fixture=fixture)
    send(status="DONE")


if __name__ == "__main__":
    run()
