"""Reproduce the Windows gaps before the first and second permit."""

import argparse
import json
import os
from pathlib import Path
from queue import Queue
import runpy
from threading import Event, Thread
from time import monotonic, sleep
from uuid import uuid4


ROOT = Path(__file__).resolve().parent
candidate = runpy.run_path(str(ROOT / "attesa.py"))
io = candidate["io"]


def main(sid):
    endpoint = io["address"] + "-fixture-" + uuid4().hex
    counts = []
    result = Queue()
    request_started = Event()
    readied = Event()

    def server():
        try:
            for name in (b"START_NATIVE", b"CLOSE_NATURAL"):
                if not request_started.wait(3):
                    raise TimeoutError("Client did not enter the fixture")
                request_started.clear()
                sleep(0.25)
                with io["serve"](endpoint, service_sid=sid, operator_sid=sid, fixture=True) as pipe:
                    readied.set()

                    def respond(raw, _client):
                        if raw != name:
                            raise ValueError("Unexpected action")
                        counts.append(name.decode("ascii"))
                        return b"fixture:" + name

                    io["transact_server"](pipe, expected_client=lambda pid: pid == os.getpid(),
                                          respond=respond, accept_seconds=2)
            result.put(None)
        except Exception as error:
            result.put(error)

    thread = Thread(target=server, daemon=True)
    thread.start()
    delayed = []
    for action in (b"START_NATIVE", b"CLOSE_NATURAL"):
        entered = False

        def recheck():
            nonlocal entered
            if not entered:
                entered = True
                assert not readied.is_set()
                request_started.set()

        started = monotonic()
        assert candidate["exchange"](endpoint, action, expected_server=os.getpid(),
            verify_reply=lambda packet: packet == b"fixture:" + action,
            recheck=recheck, fixture=True, readiness_seconds=1.5, total_seconds=3.0)
        delayed.append(monotonic() - started >= 0.2)
        readied.clear()
    thread.join(timeout=3)
    assert not thread.is_alive()
    error = result.get_nowait()
    if error is not None:
        raise error
    assert counts == ["START_NATIVE", "CLOSE_NATURAL"] and all(delayed)

    verified = False

    def unwanted(_packet):
        nonlocal verified
        verified = True
        return False

    absent = io["address"] + "-fixture-" + uuid4().hex
    try:
        candidate["exchange"](absent, b"START_NATIVE", expected_server=os.getpid(),
            verify_reply=unwanted, recheck=lambda: None, fixture=True,
            readiness_seconds=0.15, total_seconds=1.0)
    except TimeoutError as error:
        assert str(error) == "DECAM_PIPE_READY_DEADLINE"
    else:
        raise AssertionError("Absent pipe was accepted")
    assert not verified
    print(json.dumps({"schema": "BKL046_DECAM_V4_PIPE_READINESS_V1", "receivedOnce": counts,
                      "twoActualWindowsReadinessGaps": all(delayed), "absentPipeTimedOutBeforeReply": True,
                      "serviceStarted": False, "admissionRequested": False, "pixInsightStarted": False}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sid")
    main(parser.parse_args().sid)
