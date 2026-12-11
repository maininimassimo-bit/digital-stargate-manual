"""Use the production relay from a separate interactive test process."""

from base64 import b64decode
import json
from os import getpid
from pathlib import Path
import runpy
import sys


ROOT = Path(__file__).resolve().parent
RELAY = runpy.run_path(str(ROOT / "relay.py"))
TRANSPORT = RELAY["transport"]()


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
            TRANSPORT["serve_observer"](name, **arguments, observer_sid=sid, service_sid=sid,
                                        respond=respond, ready=lambda index: send(status="READY", index=index),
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
