"""Capture and close one original window from the verified DECam terminal receipt."""
from hashlib import sha256
import json
from pathlib import Path
from os import fsync
import re
from time import time_ns


HEX = re.compile("[0-9a-f]{64}")
OPERATION = "BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001"
WINDOW_KEYS = ("pid", "hwnd", "session", "creationFiletime", "reservation", "request")


def require(ok, code):
    if not ok:
        raise ValueError(code)


def canonical(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def digest(raw):
    return sha256(raw).hexdigest()


def now_ms():
    return time_ns()//1000000


class DecamClose:
    def __init__(self, *, window_call, wait_window_gone, open_locks):
        self._window_call = window_call
        self._wait_window_gone = wait_window_gone
        self._attempted = False
        self._open_locks = open_locks
        self._locks = None

    def run(self, *, directory, read_terminal, target, observe_original, authorize, consume,
            check_custody, wait_original_exit, check_settings_after_exit):
        require(not self._attempted, "DECAM_CLOSE_NO_RETRY")
        self._attempted = True
        directory = Path(directory)
        expected = dict(target)
        receipt_path = directory/"decam-terminal.json"
        frame = directory/"decam-terminal-frame.png"
        receipt = read_terminal()
        require(type(receipt) is dict and set(receipt) == {"observed", "receiptSha256"}, "DECAM_CLOSE_TERMINAL")
        result = receipt["observed"]
        scope = result["scope"]
        stage_names = [row["field"] for row in result["stages"]]
        receipt_raw = canonical(result)
        require(type(result["slot"]) is int and result["slot"] == 221 and
                result["schema"] == "BKL046_DECAM_TERMINAL_V1" and
                scope["reservation"] == expected["reservation"] and
                scope["session"] == expected["session"] and
                scope["operation"] == expected["operation"] == OPERATION and
                scope["request"] == expected["scientificRequest"] and
                result["nonce"] == expected["request"] and
                result["descriptorSha256"] == expected["descriptorSha256"] and
                all(HEX.fullmatch(expected[key]) for key in ("claimSha256", "acquiredSha256",
                      "originalSha256", "imageSha256", "descriptorSha256")) and
                stage_names in (["Orion"], ["Orion", "M20"]) and
                all(HEX.fullmatch(row[key]) for row in result["stages"]
                    for key in ("requestSha256", "replySha256")) and
                digest(receipt_raw) == receipt["receiptSha256"], "DECAM_CLOSE_TERMINAL_BINDING")

        def still_live():
            require(read_terminal() == receipt and receipt_path.read_bytes() == receipt_raw,
                    "DECAM_CLOSE_TERMINAL_DRIFT")
            record = observe_original()
            require(record["state"] == "ORIGINAL_HANDLE_RUNNING" and record["sameOriginalPopenAndHandle"] is True and
                    (record["pid"], record["creationFiletime"], record["imageSha256"]) ==
                    (expected["pid"], expected["creationFiletime"], expected["imageSha256"]),
                    "DECAM_CLOSE_ORIGINAL_HANDLE")
            require(check_custody() is True, "DECAM_CLOSE_CUSTODY")

        still_live()
        first = self._window_call(expected, frame, close=False)
        require(all(type(first[key]) is type(expected[key]) and first[key] == expected[key] for key in WINDOW_KEYS),
                "DECAM_CLOSE_CAPTURE_SCOPE")
        picture = frame.read_bytes()
        frame_hash = digest(picture)
        authorization = dict(action="CLOSE_NATURAL", operation=OPERATION, reservation=scope["reservation"],
              request=scope["request"], nonce=result["nonce"], slot=221, descriptorSha256=result["descriptorSha256"],
              bindingSha256=expected["claimSha256"], terminalSha256=receipt["receiptSha256"], frameSha256=frame_hash,
              pid=expected["pid"], hwnd=expected["hwnd"], session=expected["session"],
              creationFiletime=expected["creationFiletime"])
        marker = directory/"decam-close-prepared.json"
        evidence = canonical(dict(schema="BKL046_DECAM_CLOSE_PREPARED_V1", **authorization,
                                  originalParentPid=expected["parentPid"], imageSha256=expected["imageSha256"],
                                  frameBytes=len(picture), terminalBytes=len(receipt_raw)))
        with marker.open("xb") as file:
            file.write(evidence)
            file.flush()
            fsync(file.fileno())
        self._locks = self._open_locks([dict(path=path.as_posix(),sha256=digest(value),byteLength=len(value))
                           for path,value in ((receipt_path,receipt_raw),(frame,picture),(marker,evidence))],
                           guard=still_live)
        self._locks.verify()
        permit = authorize(dict(authorization))
        require(type(permit) is dict and set(permit) == set(authorization)|{"expiresMs"} and
                all(type(permit[key]) is type(value) and permit[key] == value for key,value in authorization.items()) and
                type(permit["expiresMs"]) is int and permit["expiresMs"] > now_ms(), "DECAM_CLOSE_AUTHORITY")
        still_live()
        require(digest(frame.read_bytes()) == frame_hash, "DECAM_CLOSE_FRAME_DRIFT")
        require(consume(dict(permit), dict(authorization)) is True, "DECAM_CLOSE_CONSUMPTION")
        still_live()
        require(permit["expiresMs"] > now_ms() and digest(frame.read_bytes()) == frame_hash,
                "DECAM_CLOSE_FINAL_FENCE")
        self._locks.verify()
        expires = min(permit["expiresMs"], now_ms()+7000)
        outcome = self._window_call(dict(expected, frameSha256=frame_hash, expiresMs=expires), frame, close=True)
        require(outcome.get("closePosted") is True and all(type(outcome[key]) is type(expected[key]) and
                outcome[key] == expected[key] for key in WINDOW_KEYS), "DECAM_CLOSE_ACK")
        witnessed = wait_original_exit()
        require(witnessed["state"] == "ORIGINAL_HANDLE_EXIT_OBSERVED" and
                witnessed["sameOriginalPopenAndHandle"] is True and
                type(witnessed["popenExitAfter"]) is int and type(witnessed["originalHandleExitCode"]) is int and
                witnessed["popenExitAfter"] == witnessed["originalHandleExitCode"] == 0 and
                (witnessed["pid"], witnessed["creationFiletime"]) == (expected["pid"], expected["creationFiletime"]) and
                int(witnessed["originalHandleExitFiletime"]) > int(expected["creationFiletime"]) and
                self._wait_window_gone(expected["hwnd"]), "DECAM_CLOSE_EXIT_UNPROVEN")
        require(check_settings_after_exit() is True, "DECAM_CLOSE_SETTINGS_AFTER_EXIT")
        self._locks.release()
        self._locks = None
        return dict(close=authorization, originalExit=witnessed, windowGone=True, releaseAuthorizedByThisModule=False)
