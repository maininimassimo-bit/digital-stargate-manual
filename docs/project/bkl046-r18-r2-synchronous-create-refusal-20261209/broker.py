"""Elevated-only custodian of two noninteractive, disposable stations."""
import ctypes as c
from ctypes import wintypes as w
import re
import sys


class SecurityAttributes(c.Structure):
    _fields_ = [("length", w.DWORD), ("descriptor", c.c_void_p), ("inherit", w.BOOL)]


class UserObjectFlags(c.Structure):
    _fields_ = [("inherit", w.BOOL), ("reserved", w.BOOL), ("flags", w.DWORD)]


def bind(dll, name, result, *args):
    method = getattr(dll, name)
    method.restype = result
    method.argtypes = args
    return method


def must(value):
    if not value:
        raise c.WinError(c.get_last_error())
    return value


def main(nonce, owner, role, spare, session):
    sid = r"S-1-(?:[0-9]+-)*[0-9]+"
    if not re.fullmatch(r"[a-f0-9]{32}", nonce) or not all(re.fullmatch(sid, p) for p in (owner, role, spare)):
        raise ValueError("Invalid fixture identifiers")
    if len({owner, role, spare}) != 3:
        raise ValueError("Fixture identities collide")
    kernel = c.WinDLL("kernel32", use_last_error=True, winmode=0x800)
    user = c.WinDLL("user32", use_last_error=True, winmode=0x800)
    adv = c.WinDLL("advapi32", use_last_error=True, winmode=0x800)
    host = bind(kernel, "GetComputerNameW", w.BOOL, w.LPWSTR, c.POINTER(w.DWORD))
    host_name = c.create_unicode_buffer(256)
    n = w.DWORD(len(host_name))
    must(host(host_name, c.byref(n)))
    if host_name.value.upper() != "DSG-SHARED":
        raise RuntimeError("Unexpected computer")
    pid = bind(kernel, "GetCurrentProcessId", w.DWORD)()
    tid = bind(kernel, "GetCurrentThreadId", w.DWORD)()
    session_id = w.DWORD()
    must(bind(kernel, "ProcessIdToSessionId", w.BOOL, w.DWORD, c.POINTER(w.DWORD))(pid, c.byref(session_id)))
    if not session_id.value or str(session_id.value) != session:
        raise RuntimeError("Broker is outside the ordinary caller session")
    close = bind(kernel, "CloseHandle", w.BOOL, w.HANDLE)
    release = bind(kernel, "LocalFree", w.HLOCAL, w.HLOCAL)
    current_process = bind(kernel, "GetCurrentProcess", w.HANDLE)
    open_token = bind(adv, "OpenProcessToken", w.BOOL, w.HANDLE, w.DWORD, c.POINTER(w.HANDLE))
    token_info = bind(adv, "GetTokenInformation", w.BOOL, w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.POINTER(w.DWORD))
    sid_text = bind(adv, "ConvertSidToStringSidW", w.BOOL, c.c_void_p, c.POINTER(w.LPWSTR))
    token, count, elevated = w.HANDLE(), w.DWORD(), w.DWORD()
    must(open_token(current_process(), 8, c.byref(token)))
    try:
        must(token_info(token, 20, c.byref(elevated), c.sizeof(elevated), c.byref(count)))
        if elevated.value != 1:
            raise RuntimeError("Temporary station creation requires a confirmed administrative token")
        if token_info(token, 1, None, 0, c.byref(count)) or c.get_last_error() != 122 or not 1 <= count.value <= 4096:
            raise RuntimeError("Unexpected token user length")
        userinfo = c.create_string_buffer(count.value)
        must(token_info(token, 1, userinfo, c.sizeof(userinfo), c.byref(count)))
        text = w.LPWSTR()
        must(sid_text(c.c_void_p.from_buffer(userinfo).value, c.byref(text)))
        try:
            if text.value != owner:
                raise RuntimeError("Use the administrator token linked to the ordinary caller account")
        finally:
            release(c.cast(text, c.c_void_p))
    finally:
        must(close(token))

    create_station = bind(user, "CreateWindowStationW", w.HANDLE, w.LPCWSTR, w.DWORD, w.DWORD, c.POINTER(SecurityAttributes))
    close_station = bind(user, "CloseWindowStation", w.BOOL, w.HANDLE)
    set_station = bind(user, "SetProcessWindowStation", w.BOOL, w.HANDLE)
    get_station = bind(user, "GetProcessWindowStation", w.HANDLE)
    create_desktop = bind(user, "CreateDesktopW", w.HANDLE, w.LPCWSTR, w.LPCWSTR, c.c_void_p,
                          w.DWORD, w.DWORD, c.POINTER(SecurityAttributes))
    close_desktop = bind(user, "CloseDesktop", w.BOOL, w.HANDLE)
    get_desktop = bind(user, "GetThreadDesktop", w.HANDLE, w.DWORD)
    set_desktop = bind(user, "SetThreadDesktop", w.BOOL, w.HANDLE)
    get_info = bind(user, "GetUserObjectInformationW", w.BOOL, w.HANDLE, c.c_int, c.c_void_p, w.DWORD, c.POINTER(w.DWORD))
    convert = bind(adv, "ConvertStringSecurityDescriptorToSecurityDescriptorW", w.BOOL, w.LPCWSTR, w.DWORD,
                   c.POINTER(c.c_void_p), c.POINTER(w.DWORD))
    open_event = bind(kernel, "OpenEventW", w.HANDLE, w.DWORD, w.BOOL, w.LPCWSTR)
    signal = bind(kernel, "SetEvent", w.BOOL, w.HANDLE)
    wait = bind(kernel, "WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD)

    def obj_info(handle, kind, value):
        n = w.DWORD()
        must(get_info(handle, kind, c.byref(value), c.sizeof(value), c.byref(n)))
        return value

    def make(constructor, sddl, *args):
        sd = c.c_void_p()
        must(convert(sddl, 1, c.byref(sd), None))
        try:
            attrs = SecurityAttributes(c.sizeof(SecurityAttributes), sd, False)
            return must(constructor(*args, c.byref(attrs)))
        finally:
            release(sd)

    original_station, original_desktop = must(get_station()), must(get_desktop(tid))
    ready = must(open_event(2, False, "Local\\DSG-R18-ready-" + nonce))
    try:
        done = must(open_event(0x100000, False, "Local\\DSG-R18-done-" + nonce))
        try:
            stations, desktops = [], []
            try:
                for kind, allowed_sid in (("A", spare), ("B", role)):
                    name = "DSGFixture" + nonce + kind
                    station = make(create_station, f"D:P(A;;0xF016F;;;{owner})(A;;0xF016F;;;{allowed_sid})", name, 1, 0x2016F)
                    stations.append(station)
                    if obj_info(station, 1, UserObjectFlags()).flags & 1:
                        raise ValueError("A station unexpectedly accepts interactive input")
                    if obj_info(station, 2, c.create_unicode_buffer(256)).value != name:
                        raise ValueError("Temporary station identity differs")
                    must(set_station(station))
                    try:
                        newdesk = make(create_desktop, f"D:P(A;;0xF01FF;;;{owner})(A;;0xF01FF;;;{role})",
                                       "Fixture", None, None, 0, 0x201FF)
                        desktops.append(newdesk)
                    finally:
                        must(set_station(original_station))
                        if get_desktop(tid) != original_desktop:
                            must(set_desktop(original_desktop))
                must(signal(ready))
                if wait(done, 45000) != 0:
                    raise RuntimeError("Ordinary fixture did not finish in time")
            finally:
                errors = []
                for handles, closer in ((desktops, close_desktop), (stations, close_station)):
                    for handle in reversed(handles):
                        if not closer(handle):
                            errors.append(c.get_last_error())
                if errors:
                    raise RuntimeError(f"Temporary graphical objects could not be retired: {errors}")
        finally:
            must(close(done))
    finally:
        must(close(ready))


if __name__ == "__main__":
    main(*sys.argv[1:])
