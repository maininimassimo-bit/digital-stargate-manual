"""Fixture for the Windows guardian protocol, isolated from the R4 registry."""

import json
import os
import sys
import time


def send(**fields):
    print(json.dumps(fields), flush=True)


def close_input():
    os.close(0)
    print("READ_END_CLOSED", file=sys.stderr, flush=True)


def await_fixture_cleanup():
    # Remain alive while the adapter attempts to use the closed pipe.
    time.sleep(60)
    raise SystemExit(4)


def receive(kind):
    request = json.loads(sys.stdin.readline())
    if request["command"] != kind:
        raise ValueError(f"Expected {kind}")
    print("READ_" + kind, file=sys.stderr, flush=True)
    return request


mode, caller = sys.argv[1:]
if mode == "bind":
    close_input()
send(status="LEASE_READY", reservation="fixture")
if mode == "bind":
    await_fixture_cleanup()

bound = receive("BIND_ORIGINAL")
send(status="ORIGINAL_BOUND", creationFiletime=bound["creationFiletime"],
     pid=bound["pid"], callerPid=int(caller))
if mode == "release":
    close_input()
    await_fixture_cleanup()
receive("RELEASE")
send(status="LEASE_RELEASED")
