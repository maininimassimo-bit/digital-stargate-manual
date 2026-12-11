"""Disposable local permit pipe; no scientific process or canonical registry."""

import json
import os
from pathlib import Path
import sys
from base64 import b64decode

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ponte import IDENTITY, PIPE, canonical, load, send


def main():
    pipe = load(PIPE, "be093b4d00cff949f26281183e6e6bc0697c63b1cf5e64e712bd5e25b717bf98")
    ids = load(IDENTITY, "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca")
    mode, nonce, sid = sys.argv[1:]
    live = ids["LiveProcess"]

    def facts(pid):
        with live(pid) as handle:
            row = handle.observe()
            return {"facts": row, "imageSha256": ids["image_digest"](Path(row["exe"]))}

    send({"server": facts(os.getpid()), "parent": facts(os.getppid())})
    for action in ("START_NATIVE", "CLOSE_NATURAL"):
        address = pipe["address"] + "-fixture-" + nonce
        with pipe["serve"](address, service_sid=sid, operator_sid=sid, fixture=True) as handle:
            send({"ready": action})
            configured = json.loads(sys.stdin.buffer.readline(4096))
            expected = configured["bridgePid"]
            if mode == "wrong_peer":
                expected += 1

            def answer(raw, _pid):
                if raw != canonical(configured["request"]) or configured["request"]["action"] != action:
                    raise ValueError("Unexpected permit request")
                return b64decode(configured["packet"], validate=True)

            try:
                used = pipe["transact_server"](handle, expected_client=lambda pid: pid == expected,
                                               respond=answer, accept_seconds=10)
            except Exception:
                send({"ack": False})
                if mode == "healthy":
                    raise
                return
            send({"ack": True, "peerMatched": used == expected})
    if mode != "healthy":
        raise ValueError("Fixture accepted a refused peer")


if __name__ == "__main__":
    main()
