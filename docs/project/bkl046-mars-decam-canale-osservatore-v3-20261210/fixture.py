"""Relay the test messages over real Win32 pipes in separate processes."""

from base64 import b64decode, b64encode
import json
from os import getpid
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from canale import LiveProcess, request_observation, serve_observer


def receive():
    line = sys.stdin.buffer.readline(10001)
    if not line.endswith(b"\n") or len(line) > 10000:
        raise ValueError("DECAM_OBSERVER_FIXTURE_INPUT")
    return json.loads(line)


def send(**row):
    print(json.dumps(row), flush=True)


def respond(challenge):
    send(status="CHALLENGE", challenge=challenge)
    return b64decode(receive()["signed"], validate=True)


def verify(packet):
    send(status="PROOF", packet=b64encode(packet).decode("ascii"))
    return receive() == {"verified": True}


def main(role, name, sid):
    with LiveProcess(getpid()) as me:
        send(status="IDENTITY", facts=me.observe())
    arguments = receive()
    try:
        if role == "observer":
            serve_observer(name, **arguments, observer_sid=sid, service_sid=sid,
                           respond=respond, ready=lambda index: send(status="READY", index=index), fixture=True)
        elif role == "service":
            for index in range(3):
                turn = receive()
                request_observation(name, **arguments, challenge=turn["challenge"], verify=verify, fixture=True)
                send(status="ACKNOWLEDGED", index=index)
        else:
            raise ValueError("DECAM_OBSERVER_FIXTURE_ROLE")
    except (OSError, ValueError) as exc:
        send(status="RETAINED", reason=str(exc))
        return 13
    send(status="DONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
