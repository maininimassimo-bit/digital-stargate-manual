"""Original Windows child identity and top-level window observation."""

import ctypes as ct
from ctypes import wintypes as wt
from hashlib import file_digest, sha256
import os
from pathlib import Path
import subprocess
from threading import Thread
from time import monotonic


HANDLE = wt.HANDLE
DWORD = wt.DWORD
ULONG = ct.POINTER(DWORD)
kernel = ct.WinDLL("kernel32", use_last_error=True)
ui = ct.WinDLL("user32", use_last_error=True)
WindowCallback = ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)


def bind(library, name, args, result):
    method = getattr(library, name)
    method.argtypes = args
    method.restype = result
    return method


times = bind(kernel, "GetProcessTimes", [HANDLE, *([ct.POINTER(wt.FILETIME)] * 4)], wt.BOOL)
image_path = bind(kernel, "QueryFullProcessImageNameW", [HANDLE, DWORD, wt.LPWSTR, ULONG], wt.BOOL)
wait = bind(kernel, "WaitForSingleObject", [HANDLE, DWORD], DWORD)
exit_status = bind(kernel, "GetExitCodeProcess", [HANDLE, ULONG], wt.BOOL)
session = bind(kernel, "ProcessIdToSessionId", [DWORD, ULONG], wt.BOOL)
enumerate_windows = bind(ui, "EnumWindows", [WindowCallback, wt.LPARAM], wt.BOOL)
get_owner = bind(ui, "GetWindowThreadProcessId", [wt.HWND, ULONG], DWORD)
is_visible = bind(ui, "IsWindowVisible", [wt.HWND], wt.BOOL)
get_title = bind(ui, "GetWindowTextW", [wt.HWND, wt.LPWSTR, ct.c_int], ct.c_int)
get_rect = bind(ui, "GetWindowRect", [wt.HWND, ct.POINTER(wt.RECT)], wt.BOOL)


def require(condition, code):
    if not condition:
        raise RuntimeError(code)


def check(ok):
    if not ok:
        raise ct.WinError(ct.get_last_error())


def session_of(pid):
    item = DWORD()
    check(session(pid, ct.byref(item)))
    return item.value


def creation(handle):
    values = [wt.FILETIME() for _ in range(4)]
    check(times(handle, *(ct.byref(value) for value in values)))
    return str((values[0].dwHighDateTime << 32) | values[0].dwLowDateTime)


def image(handle):
    text = ct.create_unicode_buffer(32768)
    length = DWORD(len(text))
    check(image_path(handle, 0, text, ct.byref(length)))
    return Path(text.value)


class ChildOutput:
    """Drain an owned pipe with bounded memory and retain only count and digest."""

    def __init__(self, stream):
        self.stream = stream
        self.result = None
        self.failed = None
        self.thread = Thread(target=self._read, name="Primary2048 child pipe", daemon=True)
        self.thread.start()

    def _read(self):
        digest = sha256()
        length = 0
        try:
            with self.stream:
                while chunk := self.stream.read1(65536):
                    digest.update(chunk)
                    length += len(chunk)
        except (OSError, ValueError) as error:
            self.failed = error
            return
        self.result = {"bytes": length, "sha256": digest.hexdigest()}



class OriginalChild:
    """Single launch against a pinned image. Process facts use Popen's original handle."""

    def __init__(self):
        self.attempted = False

    def launch(self, executable, pin, arguments, *, no_console=False):
        require(not self.attempted, "ORIGINAL_LAUNCH_ALREADY_ATTEMPTED")
        self.attempted = True
        expected = Path(executable)
        require(expected.is_absolute() and expected.is_file(), "ORIGINAL_INVALID_IMAGE_PATH")
        with expected.open("rb") as source:
            require(file_digest(source, "sha256").hexdigest() == pin, "ORIGINAL_IMAGE_HASH")
        self._child = subprocess.Popen([str(expected), *arguments], executable=str(expected),
                                       shell=False, close_fds=True,
                                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, creationflags=(
                                           subprocess.CREATE_NO_WINDOW if no_console else 0))
        self._streams = self._child.stdin, self._child.stdout, self._child.stderr
        self._drains = {name: ChildOutput(getattr(self._child, name)) for name in ("stdout", "stderr")}
        self._handle = int(self._child._handle)
        self._pid = self._child.pid
        self.creation_filetime = creation(self._handle)
        self.session_id = session_of(self._pid)
        require(image(self._handle) == expected, "ORIGINAL_IMAGE_PATH_MISMATCH")
        require(self.session_id > 0 and self.session_id == session_of(os.getpid()), "ORIGINAL_UI_SESSION")
        require(self.observe()["state"] == "RUNNING", "ORIGINAL_EXITED_DURING_PIN")
        self.image = str(expected)
        self.image_sha256 = pin

    def observe(self):
        require(hasattr(self, "_handle") and self._child.pid == self._pid
                and int(self._child._handle) == self._handle
                and all(actual is expected for actual, expected in
                        zip((self._child.stdin, self._child.stdout, self._child.stderr), self._streams)),
                "ORIGINAL_OBJECT_CHANGED")
        require(all(channel.failed is None for channel in self._drains.values()), "ORIGINAL_OUTPUT_DRAIN_FAILED")
        require(creation(self._handle) == self.creation_filetime, "ORIGINAL_BIRTH_CHANGED")
        state = wait(self._handle, 0)
        if state == 258:
            return {"state": "RUNNING", "pid": self._pid, "creationFiletime": self.creation_filetime}
        require(state == 0, "ORIGINAL_WAIT_FAILED")
        code = DWORD()
        check(exit_status(self._handle, ct.byref(code)))
        require(self._child.poll() == code.value, "ORIGINAL_EXIT_CODE_MISMATCH")
        return {"state": "EXITED", "exitCode": code.value, "pid": self._pid,
                "creationFiletime": self.creation_filetime}

    def output_evidence(self, seconds=5):
        """Attest both streams only after the original process and both pipes close."""
        require(type(seconds) in (int, float) and 0 <= seconds <= 10, "ORIGINAL_OUTPUT_WAIT")
        before = self.observe()
        require(before["state"] == "EXITED", "ORIGINAL_OUTPUT_REQUIRES_EXIT")
        deadline = monotonic() + seconds
        for channel in self._drains.values():
            channel.thread.join(max(0., deadline - monotonic()))
            require(not channel.thread.is_alive() and channel.result is not None and channel.failed is None,
                    "ORIGINAL_OUTPUT_NOT_FINAL")
        require(before == self.observe(), "ORIGINAL_OUTPUT_IDENTITY_CHANGED")
        return {"originalExit": before, "streams": {name: dict(channel.result) for name, channel in self._drains.items()}}



    def window(self, title_matches):
        require(self.observe()["state"] == "RUNNING", "ORIGINAL_NOT_RUNNING")
        found = []

        @WindowCallback
        def candidate(hwnd, _):
            pid = DWORD()
            if get_owner(hwnd, ct.byref(pid)) and pid.value == self._pid and is_visible(hwnd):
                text = ct.create_unicode_buffer(1024)
                if get_title(hwnd, text, len(text)) and title_matches(text.value):
                    found.append((int(hwnd), text.value))
            return True

        check(enumerate_windows(candidate, 0))
        require(bool(found), "ORIGINAL_WINDOW_NOT_PRESENT")
        require(len(found) == 1, "ORIGINAL_WINDOW_NOT_UNIQUE")
        hwnd, title = found[0]
        pid, bounds = DWORD(), wt.RECT()
        require(get_owner(hwnd, ct.byref(pid)) and pid.value == self._pid and is_visible(hwnd),
                "ORIGINAL_WINDOW_OWNER_CHANGED")
        check(get_rect(hwnd, ct.byref(bounds)))
        require(self.observe()["state"] == "RUNNING", "ORIGINAL_EXITED_DURING_WINDOW_OBSERVATION")
        return {"hwnd": str(hwnd), "title": title, "pid": self._pid,
                "creationFiletime": self.creation_filetime, "sessionId": self.session_id,
                "bounds": (bounds.left, bounds.top, bounds.right, bounds.bottom)}

PIXINSIGHT_IMAGE = Path(r"C:\Program Files\PixInsight\bin\PixInsight.exe")
PIXINSIGHT_SHA256 = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
get_current_process = bind(kernel, "GetCurrentProcess", [], HANDLE)


def native_process_metadata(child, binding, plan_sha256, worker_sha256):
    """Render the native startup identity from the original Python parent only."""
    import re

    require(Path(child.image) == PIXINSIGHT_IMAGE and child.image_sha256 == PIXINSIGHT_SHA256,
            "ORIGINAL_PIXINSIGHT_IMAGE_REQUIRED")
    require(all(type(pin) is str and re.fullmatch(r"[0-9a-f]{64}", pin)
                for pin in (plan_sha256, worker_sha256)), "ORIGINAL_EXACT_SUBJECT_PINS_REQUIRED")
    pid = os.getpid()
    birth = creation(get_current_process())
    require(binding["schema"] == "BKL046_PRIMARY2048_GUARDIAN_CONTEXT_DRAFT_V1"
            and binding["originalParent"] == {"pid": pid, "creationFiletime": birth},
            "ORIGINAL_METADATA_PARENT_NOT_BOUND")
    observation = child.observe()
    require(observation["state"] == "RUNNING" and observation["pid"] != pid,
            "ORIGINAL_METADATA_REQUIRES_LIVE_CHILD")
    return {
        "schema": "BKL046_PRIMARY2048_ORIGINAL_NATIVE_HOST_V1",
        "bank": binding["bank"], "operation": binding["operation"],
        "reservation": binding["reservation"], "originalParentPid": pid,
        "originalParentCreationFiletime": birth, "sourcePlanSha256": plan_sha256,
        "workerSha256": worker_sha256, "pid": observation["pid"],
        "creationFiletime": observation["creationFiletime"], "sessionId": child.session_id,
        "imageSha256": child.image_sha256,
    }