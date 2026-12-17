"""Verify narrow process access on a disposable child using the Windows API."""

from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "accesso.py"))
P = ct.c_void_p


class SidAttributes(ct.Structure):
    _fields_ = [("sid", P), ("attributes", w.DWORD)]


class GenericMapping(ct.Structure):
    _fields_ = [(name, w.DWORD) for name in ("read", "write", "execute", "all")]


def refuse(attempt, expected):
    try:
        attempt()
    except ValueError as error:
        assert str(error) == expected, str(error)
    else:
        raise AssertionError(expected)


def checked(ok):
    if not ok:
        raise ct.WinError(ct.get_last_error())


def restrictive_token(stack, sid):
    api, security, kernel = (API[key] for key in ("api", "security", "kernel"))
    current = api(kernel, "GetCurrentProcess", [], w.HANDLE)
    open_token = api(security, "OpenProcessToken", [w.HANDLE, w.DWORD, ct.POINTER(w.HANDLE)], w.BOOL)
    create = api(security, "CreateRestrictedToken",
                 [w.HANDLE, w.DWORD, w.DWORD, P, w.DWORD, P, w.DWORD,
                  ct.POINTER(SidAttributes), ct.POINTER(w.HANDLE)], w.BOOL)
    duplicate = api(security, "DuplicateToken", [w.HANDLE, w.DWORD, ct.POINTER(w.HANDLE)], w.BOOL)
    own, restricted, result = w.HANDLE(), w.HANDLE(), w.HANDLE()
    checked(open_token(current(), 0x000A, ct.byref(own)))
    stack.callback(API["close_handle"], own)
    group = SidAttributes(sid, 0)
    checked(create(own, 1, 0, None, 0, None, 1, ct.byref(group), ct.byref(restricted)))
    stack.callback(API["close_handle"], restricted)
    checked(duplicate(restricted, 2, ct.byref(result)))
    stack.callback(API["close_handle"], result)
    return result


def access(handle, token, desired):
    with ExitStack() as stack:
        acl, descriptor = P(), P()
        code = API["get_info"](handle, API["PROCESS_OBJECT"], 7, None, None, ct.byref(acl), None,
                               ct.byref(descriptor))
        if descriptor:
            stack.callback(API["free"], descriptor)
        API["error_code"](code)
        check = API["api"](API["security"], "AccessCheck", [
            P, w.HANDLE, w.DWORD, ct.POINTER(GenericMapping), P,
            ct.POINTER(w.DWORD), ct.POINTER(w.DWORD), ct.POINTER(w.BOOL),
        ], w.BOOL)
        privilege = ct.create_string_buffer(1024)
        length, granted, accepted = w.DWORD(len(privilege)), w.DWORD(), w.BOOL()
        mapping = GenericMapping(0x20410, 0x203EB, 0x120000, 0x1FFFFF)
        checked(check(descriptor, token, desired, ct.byref(mapping), privilege,
                      ct.byref(length), ct.byref(granted), ct.byref(accepted)))
        return bool(accepted.value) and granted.value == desired


def exercise():
    with subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", "import sys; sys.stdin.buffer.read(1)"],
                          stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW) as child:
        try:
            with ExitStack() as stack:
                handle = API["open_process"](API["QUERY_AND_WAIT"] | API["READ_CONTROL"], False, child.pid)
                checked(handle)
                stack.callback(API["close_handle"], handle)
                expected = API["facts"](handle)
                refuse(lambda: API["grant_query_and_wait"]({**expected, "pid": os.getppid()}),
                       "DECAM_PROCESS_ACL_RELATION")
                sid = P()
                checked(API["parse_sid"](API["OPERATOR_SID"], ct.byref(sid)))
                stack.callback(API["free"], sid)
                sid_bytes = ct.string_at(sid, API["sid_length"](sid))
                limited = restrictive_token(stack, sid)
                _, original = API["read_acl"](handle, stack)
                assert not access(handle, limited, API["QUERY_AND_WAIT"])
                refuse(lambda: API["grant_query_and_wait"]({**expected, "creationFiletime": "1"}),
                       "DECAM_PROCESS_ACL_IDENTITY")
                _, unchanged = API["read_acl"](handle, stack)
                assert unchanged == original
                assert API["grant_query_and_wait"](expected) is True
                assert API["grant_query_and_wait"](expected) is False
                _, current = API["read_acl"](handle, stack)
                exact = (0, 0, API["QUERY_AND_WAIT"], sid_bytes)
                assert current.count(exact) == 1 and [ace for ace in current if ace != exact] == original
                assert access(handle, limited, API["QUERY_AND_WAIT"])
                for forbidden in (1, 2, 0x20, API["WRITE_DAC"]):
                    assert not access(handle, limited, forbidden)
                child.stdin.close()
                assert child.wait(timeout=5) == 0
                refuse(lambda: API["facts"](handle), "DECAM_PROCESS_ACL_EXITED")
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)


if __name__ == "__main__":
    exercise()
    print(json.dumps({"actualWindowsProcessAcl": True, "actualRestrictedAccessCheck": True,
                      "queryAndWaitOnly": True, "otherAcesPreserved": True,
                      "wrongCreationTimeRejectedBeforeMutation": True, "idempotent": True,
                      "outsideProcessTreeRejectedBeforeOpen": True,
                      "exitedProcessRejected": True, "productionServiceTokenUsed": False,
                      "productionProcessChanged": False, "admissionRequested": False,
                      "pixInsightStarted": False}, indent=2))
