"""Announce the original bridge, then bind it to a verified DECam SCM process."""

from base64 import b64encode
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from time import monotonic, sleep


ROOT = Path(__file__).resolve().parent
WAIT = ROOT.parent / "BKL046-MARS-DECam-Attesa-Pipe-V4-20261210/attesa.py"
ACCESS = ROOT.parent / "BKL046-MARS-DECam-Accesso-Launcher-SCM-V4-20261210/accesso.py"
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


def valid_identity(entry):
    if set(entry) != {"facts", "imageSha256"} or not re.fullmatch("[a-f0-9]{64}", entry["imageSha256"]):
        raise ValueError("DECAM_BRIDGE_PROCESS")
    facts = entry["facts"]
    if (set(facts) != {"pid", "session", "creationFiletime", "exe"}
            or type(facts["pid"]) is not int or facts["pid"] <= 0):
        raise ValueError("DECAM_BRIDGE_PROCESS")


def await_process(open_process, scm_check, timeout=12, clock=monotonic, delay=sleep):
    deadline = clock() + timeout
    while True:
        scm_check()
        try:
            return open_process()
        except OSError as error:
            remaining = deadline - clock()
            if error.winerror != 5 or remaining <= 0:
                raise
            delay(min(0.05, remaining))


def main():
    wait = load(WAIT, "964c9a7d058410b12d950f4c5ba6a61f9fc34284dff29791fe3feac5e7df526a")
    identity = load(IDENTITY, "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")
    initial = frame()
    if set(initial) != {"parent", "nonce", "fixture"} or type(initial["fixture"]) is not bool:
        raise ValueError("DECAM_BRIDGE_BINDING")
    fixture = initial["fixture"]
    scm = load(ROOT.parent / "BKL046-MARS-DECam-Legame-SCM-V4-20261210/scm.py", "4efac1c8bd4a7bfafab11f372f9d50a8204306828ca423dcbd25c5008a1b3fc0")
    parent = initial["parent"]
    valid_identity(parent)
    own = parent["facts"]
    if (own["pid"] != os.getppid() or own["session"] <= 0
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
        root = run.enter_context(LiveProcess(own["pid"]))
        bridge = run.enter_context(LiveProcess(os.getpid()))
        held(root, parent, image=True)
        bridge_facts = bridge.observe()
        if bridge_facts["session"] != own["session"]:
            raise ValueError("DECAM_BRIDGE_SESSION")
        # Announce only after its own query/wait ACE is present.
        access = load(ACCESS, "b822b765b1f6da1b433a1cebd47b86e2c0805df2663c5df0e6eb0da4a3ec9648")
        access["grant_query_and_wait"]({key: bridge_facts[key] for key in ("pid", "session", "creationFiletime")})
        send({"status": "PARKED", "bridge": {"facts": bridge_facts,
                                             "imageSha256": image_digest(Path(bridge_facts["exe"]))}})
        binding = frame()
        if set(binding) != {"server", "scmImagePathSha256"} or fixture != (binding["scmImagePathSha256"] is None):
            raise ValueError("DECAM_BRIDGE_SERVICE_BINDING")
        if fixture:
            server = binding["server"]
            valid_identity(server)
            pid = server["facts"]["pid"]
        else:
            server = None
            pid = binding["server"]
        if type(pid) is not int or not 0 < pid <= 0xffffffff or pid in (own["pid"], os.getpid()):
            raise ValueError("DECAM_BRIDGE_SERVICE_SCOPE")
        scm_check = (lambda: None) if fixture else run.enter_context(
            scm["retain"](binding["scmImagePathSha256"], pid))
        service = run.enter_context(await_process(lambda: LiveProcess(pid), scm_check, timeout=0 if fixture else 12))
        facts = service.observe()
        if (facts["pid"] != pid or facts["session"] != (own["session"] if fixture else 0)
                or int(facts["creationFiletime"]) <= int(bridge_facts["creationFiletime"])
                or Path(facts["exe"]) != Path(sys.executable)):
            raise ValueError("DECAM_BRIDGE_SERVICE_SCOPE")
        if not fixture:
            server = {"facts": facts, "imageSha256": "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"}

        def recheck():
            scm_check()
            held(service, server)
            held(root, parent)
            if bridge.observe() != bridge_facts:
                raise ValueError("DECAM_BRIDGE_SESSION")

        held(service, server, image=True)
        recheck()
        send({"status": "READY", "pid": os.getpid(), "server": server})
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
                    expected_server=pid, verify_reply=verify, recheck=recheck, fixture=fixture)
            except TimeoutError as error:
                if str(error) == "DECAM_PIPE_READY_DEADLINE":
                    send({"error": str(error)})
                raise
            recheck()
            send({"acknowledged": acknowledged})


if __name__ == "__main__":
    main()
