"""Own one Windows process from creation through observed exit."""

import ctypes
from ctypes import wintypes
from hashlib import file_digest
import os
from pathlib import Path
import subprocess
from time import monotonic, sleep


PIXINSIGHT = Path(r"C:\Program Files\PixInsight\bin\PixInsight.exe")
PIXINSIGHT_SHA = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
WINDOW_WAIT = 258
WINDOW_SIGNALED = 0


def require(value, reason):
    if not value:
        raise ValueError(reason)


def configure(library, signatures):
    for symbol, (arguments, result) in signatures.items():
        function = getattr(library, symbol)
        function.argtypes, function.restype = arguments, result
    return library


def sha256_file(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


class OwnedProcess:
    """Keep the original Popen and its own kernel handle. Never adopt or stop another process."""

    def __init__(self, *, image, image_sha256, session, assert_live):
        require(type(session) is int and session > 0 and callable(assert_live), "DECAM_PROCESS_SESSION")
        self._image = Path(image)
        require(self._image.is_absolute() and self._image.resolve(strict=True) == self._image,
                "DECAM_PROCESS_IMAGE_PATH")
        self._sha256, self._session, self._live = image_sha256, session, assert_live
        self._attempted, self._child, self._handle, self._initial = False, None, None, None
        self._creation_entered = False
        self._kernel = configure(ctypes.WinDLL("kernel32", use_last_error=True), {
            "GetProcessTimes": ([wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)]*4, wintypes.BOOL),
            "QueryFullProcessImageNameW": ([wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                           ctypes.POINTER(wintypes.DWORD)], wintypes.BOOL),
            "ProcessIdToSessionId": ([wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)], wintypes.BOOL),
            "WaitForSingleObject": ([wintypes.HANDLE, wintypes.DWORD], wintypes.DWORD),
            "GetExitCodeProcess": ([wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)], wintypes.BOOL),
        })

    @property
    def child(self):
        return self._child

    @property
    def creation_entered(self):
        return self._creation_entered

    def _guard(self):
        require(self._live() is True, "DECAM_PROCESS_ADMISSION")

    def launch(self, argv, *, cwd, env, stdout, stderr):
        require(not self._attempted, "DECAM_PROCESS_LAUNCH_ALREADY_ATTEMPTED")
        self._attempted = True
        require(type(argv) is tuple and len(argv) > 1 and Path(argv[0]) == self._image
                and all(type(arg) is str and arg and "\x00" not in arg for arg in argv),
                "DECAM_PROCESS_LAUNCH_COMMAND")
        self._guard()
        caller_session = wintypes.DWORD()
        if not self._kernel.ProcessIdToSessionId(os.getpid(), ctypes.byref(caller_session)):
            raise ctypes.WinError(ctypes.get_last_error())
        require(caller_session.value == self._session, "DECAM_PROCESS_SESSION")
        require(sha256_file(self._image) == self._sha256, "DECAM_PROCESS_IMAGE_PIN")
        self._guard()
        self._creation_entered = True
        child = subprocess.Popen(argv, executable=str(self._image), cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                 stdout=stdout, stderr=stderr, shell=False, close_fds=True)
        self._child = child
        self._handle = int(child._handle)
        self._initial = self._facts_running()
        self._guard()
        return child

    def _require_handle(self):
        require(self._child is not None and int(self._child._handle) == self._handle,
                "DECAM_PROCESS_ORIGINAL_HANDLE")

    def _clocks(self):
        self._require_handle()
        stamps = [wintypes.FILETIME() for _ in range(4)]
        if not self._kernel.GetProcessTimes(self._handle, *(ctypes.byref(stamp) for stamp in stamps)):
            raise ctypes.WinError(ctypes.get_last_error())
        return tuple(stamp.dwHighDateTime << 32 | stamp.dwLowDateTime for stamp in stamps[:2])

    def _facts_running(self):
        self._require_handle()
        require(self._kernel.WaitForSingleObject(self._handle, 0) == WINDOW_WAIT and self._child.poll() is None,
                "DECAM_PROCESS_NOT_RUNNING")
        birth, _ = self._clocks()
        session = wintypes.DWORD()
        name = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(name))
        if not self._kernel.ProcessIdToSessionId(self._child.pid, ctypes.byref(session)) or not (
            self._kernel.QueryFullProcessImageNameW(self._handle, 0, name, ctypes.byref(size))
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        require(session.value == self._session and Path(name.value) == self._image
                and self._kernel.WaitForSingleObject(self._handle, 0) == WINDOW_WAIT,
                "DECAM_PROCESS_RUNNING_IDENTITY")
        return dict(pid=self._child.pid, creationFiletime=str(birth), session=session.value, exe=name.value)

    def observe(self):
        self._guard()
        observed = self._facts_running()
        require(observed == self._initial, "DECAM_PROCESS_IDENTITY_DRIFT")
        return observed

    def inspect_handle(self):
        self._require_handle()
        require(self._initial is not None, "DECAM_PROCESS_UNATTESTED")
        birth, _ = self._clocks()
        status = self._kernel.WaitForSingleObject(self._handle, 0)
        require(status in (WINDOW_SIGNALED, WINDOW_WAIT)
                and str(birth) == self._initial["creationFiletime"], "DECAM_PROCESS_HANDLE_STATE")
        if status == WINDOW_WAIT:
            facts = self.observe()
            return dict(facts, state="ORIGINAL_HANDLE_RUNNING", sameOriginalPopenAndHandle=True,
                        imageSha256=self._sha256)
        code = wintypes.DWORD()
        if not self._kernel.GetExitCodeProcess(self._handle, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        after_birth, end = self._clocks()
        require(self._child.poll() == code.value and after_birth == birth and end > birth,
                "DECAM_PROCESS_EXIT_READBACK")
        return dict(self._initial, state="ORIGINAL_HANDLE_EXIT_OBSERVED", sameOriginalPopenAndHandle=True,
                    imageSha256=self._sha256, originalHandleExitFiletime=str(end),
                    originalHandleExitCode=code.value, popenExitAfter=code.value)

    def wait_original_exit(self, seconds):
        require(type(seconds) in (int,float) and 0 < seconds <= 60, "DECAM_PROCESS_WAIT_BOUND")
        self._require_handle()
        self._child.wait(timeout=seconds)
        return self.inspect_handle()

    def wait_original_window(self, seconds):
        require(type(seconds) in (int,float) and 0 < seconds <= 60, "DECAM_PROCESS_WINDOW_BOUND")
        callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        user = configure(ctypes.WinDLL("user32", use_last_error=True), {
            "EnumWindows": ([callback,wintypes.LPARAM],wintypes.BOOL),
            "GetWindowThreadProcessId": ([wintypes.HWND,ctypes.POINTER(wintypes.DWORD)],wintypes.DWORD),
            "IsWindowVisible": ([wintypes.HWND],wintypes.BOOL),
            "IsWindowEnabled": ([wintypes.HWND],wintypes.BOOL),
            "GetWindowTextW": ([wintypes.HWND,wintypes.LPWSTR,ctypes.c_int],ctypes.c_int),
        })
        deadline = monotonic()+seconds
        while monotonic()<deadline:
            facts = self.observe()
            windows = []

            @callback
            def visit(hwnd, _):
                pid = wintypes.DWORD()
                if user.IsWindowVisible(hwnd) and user.GetWindowThreadProcessId(hwnd,ctypes.byref(pid)) and pid.value==facts["pid"]:
                    title = ctypes.create_unicode_buffer(200)
                    copied = user.GetWindowTextW(hwnd,title,len(title))
                    windows.append((int(hwnd), title.value, copied, bool(user.IsWindowEnabled(hwnd))))
                return True

            if not user.EnumWindows(visit, 0):
                raise ctypes.WinError(ctypes.get_last_error())
            require(self.observe() == facts, "DECAM_PROCESS_WINDOW_ORIGINAL_CHANGED")
            if len(windows)==1:
                hwnd,title,copied,enabled=windows[0]
                if enabled and 0<copied<199:
                    return dict(facts, hwnd=hwnd, title=title)
            sleep(.025)
        raise TimeoutError("DECAM_PROCESS_WINDOW_DEADLINE")


def pixinsight_owner(*, session, assert_live):
    return OwnedProcess(image=PIXINSIGHT,image_sha256=PIXINSIGHT_SHA,session=session,assert_live=assert_live)
