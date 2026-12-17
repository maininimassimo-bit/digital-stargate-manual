"""Verify the effective process and SCM identity before operator-key custody."""

from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import os
from pathlib import Path
import socket


ROOT = Path(__file__).resolve().parent
SCM_SOURCE = ROOT.parent / "BKL046-MARS-DECam-Legame-SCM-V4-20261210/scm.py"
SCM_SHA = "4efac1c8bd4a7bfafab11f372f9d50a8204306828ca423dcbd25c5008a1b3fc0"
OPERATOR_SID = "S-1-5-80-726993227-3746257700-2751424190-944329698-1838485362"
TOKEN_QUERY = 8
TOKEN_USER, TOKEN_TYPE, TOKEN_RESTRICTED_SIDS, TOKEN_SESSION = 1, 8, 11, 12
TOKEN_PRIMARY = 1
ERROR_NO_TOKEN = 1008
kernel = ct.WinDLL("kernel32", use_last_error=True)
security = ct.WinDLL("advapi32", use_last_error=True)


class SidAttributes(ct.Structure):
    _fields_ = [("sid", ct.c_void_p), ("attributes", w.DWORD)]


class SidGroups(ct.Structure):
    _fields_ = [("count", w.DWORD), ("groups", SidAttributes * 1)]


def signature(dll, name, args, restype):
    call = getattr(dll, name)
    call.argtypes, call.restype = args, restype
    return call


current_process = signature(kernel, "GetCurrentProcess", [], w.HANDLE)
current_thread = signature(kernel, "GetCurrentThread", [], w.HANDLE)
close = signature(kernel, "CloseHandle", [w.HANDLE], w.BOOL)
free = signature(kernel, "LocalFree", [ct.c_void_p], ct.c_void_p)
process_session = signature(kernel, "ProcessIdToSessionId", [w.DWORD, ct.POINTER(w.DWORD)], w.BOOL)
open_process_token = signature(security, "OpenProcessToken", [w.HANDLE, w.DWORD, ct.POINTER(w.HANDLE)], w.BOOL)
open_thread_token = signature(security, "OpenThreadToken", [w.HANDLE, w.DWORD, w.BOOL, ct.POINTER(w.HANDLE)], w.BOOL)
information = signature(security, "GetTokenInformation", [w.HANDLE, ct.c_int, ct.c_void_p, w.DWORD,
                                                        ct.POINTER(w.DWORD)], w.BOOL)
restricted = signature(security, "IsTokenRestricted", [w.HANDLE], w.BOOL)
string_sid = signature(security, "ConvertSidToStringSidW", [ct.c_void_p, ct.POINTER(w.LPWSTR)], w.BOOL)


def token_buffer(token, kind):
    needed = w.DWORD()
    if information(token, kind, None, 0, ct.byref(needed)) or ct.get_last_error() != 122 or not 0 < needed.value <= 65536:
        raise ValueError("DECAM_OPERATOR_TOKEN_SIZE")
    raw = ct.create_string_buffer(needed.value)
    if not information(token, kind, raw, len(raw), ct.byref(needed)):
        raise ct.WinError(ct.get_last_error())
    return raw


def sid_string(sid):
    pointer = w.LPWSTR()
    if not string_sid(sid, ct.byref(pointer)):
        raise ct.WinError(ct.get_last_error())
    try:
        return pointer.value
    finally:
        free(pointer)


def observe(token):
    raw_user = token_buffer(token, TOKEN_USER)
    raw_groups = token_buffer(token, TOKEN_RESTRICTED_SIDS)
    count = w.DWORD.from_buffer(raw_groups).value
    offset = SidGroups.groups.offset
    if count and offset + count * ct.sizeof(SidAttributes) > len(raw_groups):
        raise ValueError("DECAM_OPERATOR_RESTRICTED_SIDS_SIZE")
    groups = (SidAttributes * count).from_buffer(raw_groups, offset) if count else ()
    return {"user": sid_string(SidAttributes.from_buffer(raw_user).sid),
            "restrictedSids": sorted({sid_string(entry.sid) for entry in groups}),
            "restricted": bool(restricted(token)),
            "session": w.DWORD.from_buffer(token_buffer(token, TOKEN_SESSION)).value,
            "type": w.DWORD.from_buffer(token_buffer(token, TOKEN_TYPE)).value}


@contextmanager
def primary_token():
    handle = w.HANDLE()
    if not open_process_token(current_process(), TOKEN_QUERY, ct.byref(handle)):
        raise ct.WinError(ct.get_last_error())
    try:
        yield handle
    finally:
        close(handle)


def assert_not_impersonating():
    thread_token = w.HANDLE()
    if open_thread_token(current_thread(), TOKEN_QUERY, True, ct.byref(thread_token)):
        close(thread_token)
        raise ValueError("DECAM_OPERATOR_IMPERSONATION")
    if ct.get_last_error() != ERROR_NO_TOKEN:
        raise ct.WinError(ct.get_last_error())


def verify(token, session):
    if (type(session) is not int or session != 0 or token["session"] != 0 or token["type"] != TOKEN_PRIMARY
            or token["user"] != OPERATOR_SID or token["restricted"] is not True
            or OPERATOR_SID not in token["restrictedSids"]):
        raise ValueError("DECAM_OPERATOR_TOKEN_SCOPE")


def require_current_token():
    if socket.gethostname().casefold() != "dsg-shared":
        raise ValueError("DECAM_OPERATOR_HOST")
    assert_not_impersonating()
    session = w.DWORD()
    if not process_session(os.getpid(), ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    with primary_token() as handle:
        token = observe(handle)
    verify(token, session.value)


@contextmanager
def retain_operator(image_path_sha256):
    """Call from the running SCM workload, before opening the operator vault."""
    require_current_token()
    source = SCM_SOURCE.read_bytes()
    if sha256(source).hexdigest() != SCM_SHA:
        raise ValueError("DECAM_OPERATOR_SCM_PIN")
    scope = {"__name__": "pinned_scm", "__file__": str(SCM_SOURCE)}
    exec(compile(source, str(SCM_SOURCE), "exec"), scope)
    with scope["retain"](image_path_sha256, os.getpid()) as scm_check:
        def recheck():
            require_current_token()
            scm_check()
        recheck()
        yield recheck
