"""Transfer two DECam permits while retaining the named-pipe server identity."""

from base64 import b64encode
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent
WAIT = ROOT / "attesa.py"
IDENTITY = Path("O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py")


def load(path, digest):
    source = path.read_bytes()
    if sha256(source).hexdigest() != digest:
        raise ValueError(f"Fixed dependency differs: {path.name}")
    scope = {"__name__": "pinned_dependency", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), scope)
    return scope


def frame():
    raw = sys.stdin.buffer.readline(16385)
    if not raw or len(raw) > 16384 or not raw.endswith(b"\n"):
        raise ValueError("DECAM_BRIDGE_FRAME")
    return json.loads(raw)


def send(value):
    print(json.dumps(value, separators=(",", ":"), allow_nan=False), flush=True)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def main():
    wait = load(WAIT, "964c9a7d058410b12d950f4c5ba6a61f9fc34284dff29791fe3feac5e7df526a")
    identity = load(IDENTITY, "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")
    initial = frame()
    if set(initial) != {"server", "parent", "nonce", "fixture", "scmImagePathSha256"} or type(initial["fixture"]) is not bool:
        raise ValueError("DECAM_BRIDGE_BINDING")
    fixture = initial["fixture"]
    scm = load(ROOT.parent / "BKL046-MARS-DECam-Legame-SCM-V4-20261210/scm.py", "4efac1c8bd4a7bfafab11f372f9d50a8204306828ca423dcbd25c5008a1b3fc0")
    if fixture and initial["scmImagePathSha256"] is not None:
        raise ValueError("DECAM_BRIDGE_FIXTURE_SCM_SCOPE")
    server, parent = initial["server"], initial["parent"]
    for entry in (server, parent):
        if set(entry) != {"facts", "imageSha256"} or not re.fullmatch("[a-f0-9]{64}", entry["imageSha256"]):
            raise ValueError("DECAM_BRIDGE_PROCESS")
        facts = entry["facts"]
        if (set(facts) != {"pid", "session", "creationFiletime", "exe"}
                or type(facts["pid"]) is not int or facts["pid"] <= 0):
            raise ValueError("DECAM_BRIDGE_PROCESS")
    own = parent["facts"]
    peer = server["facts"]
    if (own["pid"] != os.getppid() or peer["pid"] in (own["pid"], os.getpid())
            or own["session"] <= 0 or peer["session"] != (own["session"] if fixture else 0)
            or not re.fullmatch("[a-f0-9]{32}", initial["nonce"])):
        raise ValueError("DECAM_BRIDGE_PROCESS_SCOPE")
    endpoint = wait["io"]["address"] + ("-fixture-" if fixture else "-") + initial["nonce"]
    LiveProcess, image_digest = identity["LiveProcess"], identity["image_digest"]

    def held(handle, expected, image=False):
        facts = handle.observe()
        if (facts != expected["facts"]
                or image and image_digest(Path(facts["exe"])) != expected["imageSha256"]):
            raise ValueError("DECAM_BRIDGE_PROCESS_DRIFT")

    with ExitStack() as run:
        scm_check = (lambda: None) if fixture else run.enter_context(scm["retain"](initial["scmImagePathSha256"], peer["pid"]))
        service = run.enter_context(LiveProcess(peer["pid"]))
        root = run.enter_context(LiveProcess(own["pid"]))
        bridge = run.enter_context(LiveProcess(os.getpid()))
        def recheck():
            scm_check()
            held(service, server)
            held(root, parent)
            if bridge.observe()["session"] != own["session"]:
                raise ValueError("DECAM_BRIDGE_SESSION")

        held(service, server, image=True)
        held(root, parent, image=True)
        recheck()
        send({"status": "READY", "pid": os.getpid()})
        for action in ("START_NATIVE", "CLOSE_NATURAL"):
            message = frame()
            if set(message) != {"request"} or message["request"].get("action") != action:
                raise ValueError("DECAM_BRIDGE_PHASE")
            recheck()

            def verify(raw):
                recheck()
                send({"packet": b64encode(raw).decode("ascii")})
                record = frame()
                if record != {"verified": True} or record["verified"] is not True:
                    return False
                recheck()
                return True

            try:
                acknowledged = wait["exchange"](endpoint, canonical(message["request"]),
                    expected_server=peer["pid"], verify_reply=verify, recheck=recheck, fixture=fixture)
            except TimeoutError as error:
                if str(error) == "DECAM_PIPE_READY_DEADLINE":
                    send({"error": str(error)})
                raise
            recheck()
            send({"acknowledged": acknowledged})


if __name__ == "__main__":
    main()
