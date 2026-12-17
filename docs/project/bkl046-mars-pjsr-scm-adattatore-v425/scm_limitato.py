"""Narrow SCM adapter for the reviewed bootstrap transition on DSG-SHARED."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
import json
import re
from socket import gethostname
import winreg


SERVICE = "DSGMarsPjsrIssuer"
ACCOUNT = "NT SERVICE\\" + SERVICE
PROBE = "f87a5b23f8aaf05be366a4af2eab229f7e615b52f13e761a25a761a16c837fd1"
CONTROL = r"C:\Program Files\DSG-MARS-PJSR-1719-Control"
PIN = re.compile(r"[a-f0-9]{64}")
NO_CHANGE = 0xffffffff
NEEDED = 122
api = ct.WinDLL("advapi32", use_last_error=True)


class Config(ct.Structure):
    _fields_ = [("serviceType", w.DWORD), ("start", w.DWORD), ("control", w.DWORD), ("command", w.LPWSTR),
                ("group", w.LPWSTR), ("tag", w.DWORD), ("dependencies", ct.c_void_p), ("account", w.LPWSTR),
                ("display", w.LPWSTR)]


class Status(ct.Structure):
    _fields_ = [(name, w.DWORD) for name in ("type", "state", "controls", "winError", "serviceError",
                                           "checkpoint", "hint", "pid", "flags")]


for name, args, rest in (
    ("OpenSCManagerW", [w.LPCWSTR, w.LPCWSTR, w.DWORD], w.HANDLE),
    ("OpenServiceW", [w.HANDLE, w.LPCWSTR, w.DWORD], w.HANDLE),
    ("CloseServiceHandle", [w.HANDLE], w.BOOL),
    ("QueryServiceConfigW", [w.HANDLE, ct.c_void_p, w.DWORD, ct.POINTER(w.DWORD)], w.BOOL),
    ("QueryServiceStatusEx", [w.HANDLE, w.DWORD, ct.c_void_p, w.DWORD, ct.POINTER(w.DWORD)], w.BOOL),
    ("ChangeServiceConfigW", [w.HANDLE, w.DWORD, w.DWORD, w.DWORD, w.LPCWSTR, w.LPCWSTR, ct.c_void_p,
                              w.LPCWSTR, w.LPCWSTR, w.LPCWSTR, w.LPCWSTR], w.BOOL),
):
    call = getattr(api, name)
    call.argtypes, call.restype = args, rest


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def command(pin):
    need(isinstance(pin, str) and PIN.fullmatch(pin), "PJSR_SCM_ADAPTER_PIN")
    return f'"{CONTROL}\\runtime\\python\\python.exe" -I -S -B "{CONTROL}\\service\\host_servizio.py" {pin}'


@contextmanager
def handle(name, rights):
    root = api.OpenSCManagerW(None, None, 1)
    if not root:
        raise ct.WinError(ct.get_last_error())
    service = None
    try:
        service = api.OpenServiceW(root, name, rights)
        if not service:
            raise ct.WinError(ct.get_last_error())
        yield service
    finally:
        if service:
            api.CloseServiceHandle(service)
        api.CloseServiceHandle(root)


def query(service):
    info, used = Status(), w.DWORD()
    if not api.QueryServiceStatusEx(service, 0, ct.byref(info), ct.sizeof(info), ct.byref(used)):
        raise ct.WinError(ct.get_last_error())
    length = w.DWORD()
    if api.QueryServiceConfigW(service, None, 0, ct.byref(length)) or ct.get_last_error() != NEEDED:
        raise ValueError("PJSR_SCM_ADAPTER_CONFIG_LENGTH")
    need(ct.sizeof(Config) <= length.value <= 8192, "PJSR_SCM_ADAPTER_CONFIG_LENGTH")
    buf = ct.create_string_buffer(length.value)
    if not api.QueryServiceConfigW(service, buf, len(buf), ct.byref(length)):
        raise ct.WinError(ct.get_last_error())
    configuration = Config.from_buffer(buf)
    return {"start": configuration.start, "command": configuration.command, "account": configuration.account,
            "serviceType": configuration.serviceType, "errorControl": configuration.control,
            "state": info.state, "pid": info.pid, "winError": info.winError, "serviceError": info.serviceError}


def privileges():
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services" + chr(92) + SERVICE) as key:
        return {name: winreg.QueryValueEx(key, name)[0] for name in ("ServiceSidType", "RequiredPrivileges")}


def prepare_change(row, restrictions, action, candidate_pin, *, qualifies_installed=False):
    candidate = command(candidate_pin)
    before = command(PROBE)
    need(candidate != before and row["command"] in (before, candidate)
         and row["account"].casefold() == ACCOUNT.casefold() and row["serviceType"] == 16 and row["errorControl"] == 1
         and restrictions == {"ServiceSidType": 3, "RequiredPrivileges": ["SeChangeNotifyPrivilege"]},
         "PJSR_SCM_ADAPTER_BOUNDARY")
    current = row["start"]
    if action == "disable":
        need(current in (3, 4), "PJSR_SCM_ADAPTER_START_SCOPE")
        return {"start": 4, "command": None}
    need(row["state"] == 1 and row["pid"] == 0 and row["winError"] == row["serviceError"] == 0
         and current == 4, "PJSR_SCM_ADAPTER_NOT_STOPPED_DISABLED")
    if action == "point":
        need(row["command"] == before, "PJSR_SCM_ADAPTER_WRONG_SOURCE")
        return {"start": NO_CHANGE, "command": candidate}
    need(action == "enable" and row["command"] == candidate and qualifies_installed is True,
         "PJSR_SCM_ADAPTER_ENABLE_GATE")
    return {"start": 3, "command": None}


def apply(action, candidate_pin, *, qualifies_installed=False):
    """Use only in the reviewed transition adapter while holding its administrative lock."""
    need(gethostname().upper() == "DSG-SHARED", "PJSR_SCM_ADAPTER_HOST")
    with handle(SERVICE, 7) as service:  # query config, query status, change config
        before = query(service)
        restricted = privileges()
        target = prepare_change(before, restricted, action, candidate_pin, qualifies_installed=qualifies_installed)
        need(query(service) == before and privileges() == restricted, "PJSR_SCM_ADAPTER_PRECHANGE_DRIFT")
        if not api.ChangeServiceConfigW(service, NO_CHANGE, target["start"], NO_CHANGE,
                                        target["command"], None, None, None, None, None, None):
            raise ct.WinError(ct.get_last_error())
        after = query(service)
        expected = {**before, "start": before["start"] if target["start"] == NO_CHANGE else target["start"],
                    "command": target["command"] or before["command"]}
        fixed = ("start", "command", "account", "serviceType", "errorControl")
        need(all(after[name] == expected[name] for name in fixed) and privileges() == restricted,
             "PJSR_SCM_ADAPTER_READBACK")
        if action != "disable":
            need(after["state"] == 1 and after["pid"] == 0 and after["winError"] == after["serviceError"] == 0,
                 "PJSR_SCM_ADAPTER_RUNTIME_DRIFT")
        return after


def inspect():
    try:
        with handle(SERVICE, 5) as service:
            return {"servicePresent": True, **query(service)}
    except OSError as exc:
        if exc.winerror == 1060:
            return {"servicePresent": False}
        raise


if __name__ == "__main__":
    print(json.dumps(inspect(), sort_keys=True))
