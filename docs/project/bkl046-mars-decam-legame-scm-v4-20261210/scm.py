"""Observe and hold the named DECam service using SCM read rights only."""

import ctypes as ct
from ctypes import wintypes as w
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import re


NAME = "DSGDecamV4Operator"
ACCOUNT = "NT SERVICE\\" + NAME
SCM = ct.WinDLL("advapi32", use_last_error=True)
PIN = re.compile(r"[a-f0-9]{64}")
COMMISSIONING = "9091d6383ca1a4af739fa16bebcc18f4b62223e2c7a40607684a9396e5f1570c"


class Configuration(ct.Structure):
    _fields_ = [("serviceType", w.DWORD), ("startType", w.DWORD), ("errorControl", w.DWORD),
                ("image", w.LPWSTR), ("group", w.LPWSTR), ("tag", w.DWORD),
                ("dependencies", w.LPWSTR), ("account", w.LPWSTR), ("display", w.LPWSTR)]


class Status(ct.Structure):
    _fields_ = [(name, w.DWORD) for name in ("serviceType", "state", "controls", "winError",
                "serviceError", "checkpoint", "waitHint", "pid", "flags")]


def signature(name, args, restype):
    call = getattr(SCM, name)
    call.argtypes, call.restype = args, restype
    return call


manager = signature("OpenSCManagerW", [w.LPCWSTR, w.LPCWSTR, w.DWORD], w.HANDLE)
service = signature("OpenServiceW", [w.HANDLE, w.LPCWSTR, w.DWORD], w.HANDLE)
close = signature("CloseServiceHandle", [w.HANDLE], w.BOOL)
configuration = signature("QueryServiceConfigW", [w.HANDLE, ct.c_void_p, w.DWORD, ct.POINTER(w.DWORD)], w.BOOL)
extended = signature("QueryServiceConfig2W", [w.HANDLE, w.DWORD, ct.c_void_p, w.DWORD, ct.POINTER(w.DWORD)], w.BOOL)
status = signature("QueryServiceStatusEx", [w.HANDLE, w.DWORD, ct.c_void_p, w.DWORD, ct.POINTER(w.DWORD)], w.BOOL)


@contextmanager
def opened():
    with ExitStack() as stack:
        db = manager(None, None, 1)
        if not db:
            raise ct.WinError(ct.get_last_error())
        stack.callback(close, db)
        handle = service(db, NAME, 5)
        if not handle:
            raise ct.WinError(ct.get_last_error())
        stack.callback(close, handle)
        yield handle


def snapshot(handle):
    needed = w.DWORD()
    if configuration(handle, None, 0, ct.byref(needed)) or ct.get_last_error() != 122 or not 0 < needed.value <= 65536:
        raise ValueError("DECAM_SCM_CONFIG_BUFFER")
    data = ct.create_string_buffer(needed.value)
    if not configuration(handle, data, len(data), ct.byref(needed)):
        raise ct.WinError(ct.get_last_error())
    cfg = ct.cast(data, ct.POINTER(Configuration)).contents
    sid_type = w.DWORD()
    if not extended(handle, 5, ct.byref(sid_type), ct.sizeof(sid_type), ct.byref(needed)):
        raise ct.WinError(ct.get_last_error())
    row = Status()
    if not status(handle, 0, ct.byref(row), ct.sizeof(row), ct.byref(needed)):
        raise ct.WinError(ct.get_last_error())
    return {"name": NAME, "account": cfg.account, "configuredType": cfg.serviceType,
            "runtimeType": row.serviceType, "startMode": cfg.startType, "sidType": sid_type.value,
            "state": row.state, "pid": row.pid, "serviceError": row.serviceError,
            "imagePathSha256": sha256((cfg.image or "").encode("utf-8")).hexdigest()}


def verify(row, image_pin, pid):
    if (not isinstance(image_pin, str) or not PIN.fullmatch(image_pin)
            or type(pid) is not int or not 0 < pid <= 0xffffffff):
        raise ValueError("DECAM_SCM_EXPECTATION")
    if image_pin == COMMISSIONING or row["imagePathSha256"] == COMMISSIONING:
        raise ValueError("DECAM_SCM_COMMISSIONING_ONLY")
    if (row["name"] != NAME or (row["account"] or "").casefold() != ACCOUNT.casefold()
            or row["configuredType"] != 16 or row["runtimeType"] != 16 or row["startMode"] != 3
            or row["sidType"] != 3 or row["imagePathSha256"] != image_pin):
        raise ValueError("DECAM_SCM_CONFIGURATION")
    if row["state"] != 4 or row["pid"] != pid or row["serviceError"] != 0:
        raise ValueError("DECAM_SCM_RUNNING_PROCESS")


@contextmanager
def retain(image_pin, pid):
    with opened() as handle:
        def recheck():
            verify(snapshot(handle), image_pin, pid)
        recheck()
        yield recheck
