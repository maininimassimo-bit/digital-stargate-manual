"""Use the production relay from a separate interactive test process."""

from base64 import b64decode
import json
from os import getpid
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
RELAY = runpy.run_path(str(ROOT.parent / "BKL046-MARS-DECam-Canale-Osservatore-Operativo-V4-20261210/relay.py"))
sys.path.insert(0, str(ROOT))
TRANSPORT = runpy.run_path(str(ROOT / "canale.py"))


def receive():
    raw = sys.stdin.buffer.readline(10001)
    if not raw.endswith(b"\n") or len(raw) > 10000:
        raise ValueError("DECAM_OBSERVER_FIXTURE_INPUT")
    return json.loads(raw)


def send(**row):
    print(json.dumps(row), flush=True)


def respond(challenge):
    send(status="CHALLENGE", challenge=challenge)
    return b64decode(receive()["signed"], validate=True)


def main(role, name, sid):
    with TRANSPORT["LiveProcess"](getpid()) as me:
        send(status="IDENTITY", facts=me.observe())
    arguments = receive()
    try:
        if role == "observer":
            expected = arguments["scope"]
            arguments["scope"] = {key: expected[key] for key in ("operation", "reservation", "session", "originalParentPid")}
            mode = arguments.pop("observer_mode")
            count = 0

            def read_scope():
                nonlocal count
                count += 1
                send(status="READ_LOCAL_SCOPE", count=count)
                value = receive()["localScope"]
                if mode == "scope-drift" and count == 2:
                    changed = dict(value)
                    changed["frameSha256"] = "0" * 64
                    return changed
                return value

            def ready(index):
                assert count == index * 2, "Window scope must not be sampled before peer request"
                send(status="READY", index=index)

            TRANSPORT["serve_observer"](name, **arguments, observer_sid=sid, service_sid=sid, read_scope=read_scope,
                                        respond=respond, ready=ready,
                                        fixture=True)
        elif role == "service":
            info = arguments.pop("fixture")
            arguments.pop("scope")
            window, exchange = RELAY["bind_relay"](
                **arguments, chain=info["chain"], read_lease=lambda: info["lease"],
                read_window=lambda: info["ticket"], fixture=True,
            )
            for index in range(3):
                turn = receive()
                window()
                packet = exchange(turn["challenge"])
                send(status="ACKNOWLEDGED", index=index, packet=packet)
        else:
            raise ValueError("DECAM_OBSERVER_FIXTURE_ROLE")
    except (OSError, ValueError) as error:
        send(status="RETAINED", reason=str(error))
        return 13
    send(status="DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
