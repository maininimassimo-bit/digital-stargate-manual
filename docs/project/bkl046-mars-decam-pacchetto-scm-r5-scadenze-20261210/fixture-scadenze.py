"""Use the production broker logic from an isolated interactive process."""

from base64 import b64decode
import json
import os
from pathlib import Path
import sys
from time import time_ns

import runpy
HERE=Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"BKL046-MARS-DECam-Broker-Operatore-V4-20261210"))
from broker import IDENTITY, canonical, load, serve_bound


def send(value):
    print(json.dumps(value, separators=(",", ":"), allow_nan=False), flush=True)


def frame():
    raw = sys.stdin.buffer.readline(16385)
    if not raw or len(raw) > 16384:
        raise ValueError("Invalid fixture frame")
    return json.loads(raw)


def main():
    ids = load(IDENTITY, "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")
    live = ids["LiveProcess"]
    mode, nonce, sid = sys.argv[1:]

    def facts(pid):
        with live(pid) as handle:
            row = handle.observe()
            return {"facts": row, "imageSha256": ids["image_digest"](Path(row["exe"]))}

    send({"server": facts(os.getpid()), "parent": facts(os.getppid())})
    configuration = frame()
    bridge_pid = configuration["bridgePid"]
    expected_pid = bridge_pid + 1 if mode == "wrong_peer" else bridge_pid
    lease = configuration["lease"]
    with live(bridge_pid) as held:
        expected = held.observe()

        def verify_bridge(pid):
            return pid == expected_pid and held.observe() == expected

        def issue(request):
            reply = frame()
            if reply["bridgePid"] != bridge_pid or canonical(reply["request"]) != canonical(request):
                raise ValueError("Mismatched fixture request")
            if mode == "lease_drift":
                lease["activeSha256"] = "9" * 64
            return b64decode(reply["packet"], validate=True)

        control=runpy.run_path(str(HERE/"controllo.py"))
        deadline=control["session_deadline"](configuration["job"],
            {"originalParentFiletime": facts(os.getppid())["facts"]["creationFiletime"]},
            (HERE/"budget-nativo.json").read_bytes(),now_ms=time_ns()//1_000_000)
        try:
            serve_bound(enrollment_nonce=nonce, expires_ms=deadline,
                        service_sid=sid, operator_sid=sid, bridge_pid=expected_pid,
                        scope=configuration["scope"], verify_bridge=verify_bridge,
                        verify_service=lambda: None, read_lease=lambda: lease,
                        issue=issue, ready=lambda action: send({"ready": action}),
                        confirmed=lambda _action: send({"ack": True, "peerMatched": True}), fixture=True)
        except Exception as error:
            send({"ack": False, "reason": str(error)})
            if mode == "healthy":
                raise
            return
        if mode != "healthy":
            raise ValueError("Fixture accepted a refused peer")


if __name__ == "__main__":
    main()
