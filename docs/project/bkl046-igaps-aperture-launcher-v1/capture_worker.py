"""Bound PrintWindow by isolating it from process custody and close authority."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import json
import struct
import subprocess
import sys

root = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(root))
from native_identity import _api, handle_facts
from window_actions import OwnedWindow
from window_identity import Windows, require


def validate_bmp(data):
    require(len(data) >= 54, "incomplete capture")
    signature, length, reserved1, reserved2, offset = struct.unpack_from("<2sIHHI", data)
    header, width, height, planes, bits, compression, size = struct.unpack_from("<IiiHHII", data, 14)
    require(signature == b"BM" and length == len(data) and not (reserved1 or reserved2)
            and offset == 54 and header == 40 and 0 < width <= 8192 and -8192 <= height < 0
            and planes == 1 and bits == 32 and compression == 0
            and size == width * -height * 4 == len(data) - offset, "invalid capture layout")


class BoundedOwnedWindow:
    def __init__(self, original):
        self._window = OwnedWindow(original)
        self.identity = dict(self._window.identity)
        self._capture_attempted = False
        self._capture_accepted = False

    def verify_live(self):
        self._window._same()

    def capture_bmp(self, *, timeout):
        require(0 < timeout <= 30, "capture timeout outside allowed range")
        require(not self._capture_attempted, "capture already attempted")
        self._window._same()
        self._capture_attempted = True
        # Only the capture helper can be terminated on timeout. It receives
        # identity and read access, never the custodian or the close request.
        try:
            result = subprocess.run(
                getattr(sys, "cfa_capture_command", [sys.executable, "-I", "-B", "-S", str(root / "capture_worker.py")]),
                input=json.dumps(self.identity).encode("ascii"),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout,
                creationflags=subprocess.CREATE_NO_WINDOW, check=False)
        except subprocess.TimeoutExpired as error:
            raise TimeoutError("capture worker exceeded deadline") from error
        require(result.returncode == 0 and not result.stderr, "capture worker failed")
        validate_bmp(result.stdout)
        self._window._same()
        self._capture_accepted = True
        return result.stdout

    def request_close_once(self):
        require(self._capture_accepted, "close requires successful original window capture")
        self._window.request_close_once()


class ReadOnlyProcess:
    def __init__(self, identity):
        self._k = _api()
        self._k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
        self._k.OpenProcess.restype = w.HANDLE
        self._k.CloseHandle.argtypes = [w.HANDLE]
        self._k.CloseHandle.restype = w.BOOL
        self._identity = identity
        self._handle = self._k.OpenProcess(0x00101000, False, identity["pid"])
        if not self._handle:
            raise c.WinError(c.get_last_error())

    def _facts(self):
        facts = handle_facts(self._k, self._handle)
        require(facts["pid"] == self._identity["pid"]
                and facts["creationFiletime"] == self._identity["creationFiletime"]
                and not facts["exited"], "capture worker observed a different or exited process")
        return facts

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._k.CloseHandle(self._handle)


def require_responsive(hwnd):
    send = Windows().u.SendMessageTimeoutW
    send.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM, w.UINT, w.UINT, c.POINTER(c.c_size_t)]
    send.restype = c.c_ssize_t
    result = c.c_size_t()
    require(send(hwnd, 0, 0, 0, 0x23, 400, c.byref(result)), "window did not answer WM_NULL")


def main():
    identity = json.loads(sys.stdin.buffer.read(512))
    require(set(identity) == {"pid", "creationFiletime", "session", "thread", "hwnd"},
            "unexpected capture identity")
    with ReadOnlyProcess(identity) as original:
        window = OwnedWindow(original)
        require(window.identity == identity, "capture worker observed a different window")
        require_responsive(window._same())
        frame = window.capture_bmp()
        require_responsive(window._same())
        validate_bmp(frame)
        sys.stdout.buffer.write(frame)


if __name__ == "__main__":
    main()