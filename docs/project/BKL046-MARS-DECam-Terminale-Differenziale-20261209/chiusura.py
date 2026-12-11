"""Use one signed close action for the original window and separately verify exit."""

import os
from pathlib import Path
from time import time_ns

from terminale import OPERATION, SCHEMA, digest, stable
from trasporto import HEX, canonical, require


IDENTITY = ("pid", "hwnd", "session", "creationFiletime", "reservation", "request")


def millis():
    return time_ns()//1_000_000


def matches(row, expected, keys):
    return all(type(row.get(key)) is type(expected[key]) and row[key] == expected[key] for key in keys)


class DifferentialClose:
    def __init__(self, *, window_call, wait_window_gone, open_locks):
        self._window_call = window_call
        self._gone = wait_window_gone
        self._open = open_locks
        self._attempted = False
        self._locks = None

    def run(self, *, terminal, directory, target, observe_original, authorize, consume,
            check_custody, wait_original_exit, verify_after_exit):
        require(not self._attempted, "DECAM_CLOSE_ALREADY_ATTEMPTED")
        self._attempted = True
        directory = Path(directory)
        expected = dict(target)
        receipt = terminal.observe()
        observed = receipt["observed"]
        require(observed["schema"] == SCHEMA and observed["slot"] == 221
                and observed["operation"] == expected["operation"] == OPERATION
                and matches(observed, expected, ("reservation", "session", "descriptorSha256"))
                and observed["request"] == expected["scientificRequest"]
                and observed["nonce"] == expected["request"]
                and observed["bindingSha256"] == expected["claimSha256"]
                and all(HEX.fullmatch(expected[key]) for key in ("imageSha256", "claimSha256")),
                "DECAM_CLOSE_TERMINAL_BINDING")

        def live():
            require(check_custody() is True and terminal.observe() == receipt, "DECAM_CLOSE_CUSTODY")
            state = observe_original()
            require(state["state"] == "ORIGINAL_HANDLE_RUNNING" and state["sameOriginalPopenAndHandle"] is True
                    and matches(state, expected, ("pid", "creationFiletime", "imageSha256")),
                    "DECAM_CLOSE_ORIGINAL_HANDLE")

        live()
        frame_path = directory / "decam-terminal-frame.png"
        capture = self._window_call(expected, frame_path, close=False)
        require(matches(capture, expected, IDENTITY), "DECAM_CLOSE_CAPTURE_SCOPE")
        picture = stable(frame_path, 16*1024*1024)
        require(picture[0].startswith(b"\x89PNG\r\n\x1a\n"), "DECAM_CLOSE_FRAME_FORMAT")
        authorization = dict(action="CLOSE_NATURAL", operation=OPERATION, reservation=expected["reservation"],
                             request=observed["request"], nonce=observed["nonce"], slot=221,
                             descriptorSha256=expected["descriptorSha256"], bindingSha256=expected["claimSha256"],
                             terminalSha256=receipt["receiptSha256"], frameSha256=digest(picture[0]),
                             pid=expected["pid"], hwnd=expected["hwnd"], session=expected["session"],
                             creationFiletime=expected["creationFiletime"])
        marker = directory / "decam-close-prepared.json"
        prepared = canonical(dict(authorization, schema="BKL046_DECAM_CLOSE_PREPARED_V1",
                                  originalParentPid=expected["parentPid"], imageSha256=expected["imageSha256"],
                                  frameBytes=len(picture[0]), terminalBytes=len(canonical(observed))))
        with marker.open("xb") as file:
            file.write(prepared)
            file.flush()
            os.fsync(file.fileno())
        self._locks = self._open([
            dict(path=path.as_posix(), byteLength=len(raw), sha256=digest(raw))
            for path,raw in ((frame_path,picture[0]),(marker,prepared))
        ], guard=live)
        permit = authorize(dict(authorization))
        require(type(permit) is dict and type(permit.get("expiresMs")) is int
                and canonical(permit) == canonical(dict(authorization, expiresMs=permit["expiresMs"]))
                and permit["expiresMs"] > millis(), "DECAM_CLOSE_PERMIT")
        self._locks.verify()
        require(consume(dict(permit), dict(authorization)) is True, "DECAM_CLOSE_CONSUMPTION")
        self._locks.verify()
        usable_until = min(permit["expiresMs"], millis()+7000)
        require(millis() < usable_until, "DECAM_CLOSE_EXPIRED")
        outcome = self._window_call(dict(expected, frameSha256=authorization["frameSha256"],
                                         expiresMs=usable_until), frame_path, close=True)
        require(outcome.get("closePosted") is True and matches(outcome, expected, IDENTITY), "DECAM_CLOSE_ACK")
        witnessed = wait_original_exit()
        require(witnessed["state"] == "ORIGINAL_HANDLE_EXIT_OBSERVED"
                and witnessed["sameOriginalPopenAndHandle"] is True
                and matches(witnessed, expected, ("pid", "creationFiletime", "imageSha256"))
                and type(witnessed["popenExitAfter"]) is int and type(witnessed["originalHandleExitCode"]) is int
                and witnessed["popenExitAfter"] == witnessed["originalHandleExitCode"] == 0
                and int(witnessed["originalHandleExitFiletime"]) > int(expected["creationFiletime"])
                and self._gone(expected["hwnd"]) is True, "DECAM_CLOSE_EXIT_UNPROVEN")
        require(verify_after_exit() is True, "DECAM_CLOSE_POST_EXIT_CUSTODY")
        self.release_after_exit(lambda: True)
        return {key:authorization[key] for key in ("reservation","terminalSha256","frameSha256","pid","creationFiletime")} | {
            "exitCode":0, "windowGone":True, "originalHandleVerified":True}

    def release_after_exit(self, confirm_exit):
        require(self._locks is not None and confirm_exit() is True, "DECAM_CLOSE_EXIT_UNPROVEN")
        self._locks.release()
        self._locks = None
