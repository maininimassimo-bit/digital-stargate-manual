"""Probe transient Windows desktops without changing any existing descriptor."""
from pathlib import Path
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
import secrets
import sys
import tempfile

origin = Path("O:/BKL046-R18-R2-Diagnosi-Loader-Ristretto-20261209/diagnostica.py")
digest = "8153d40645d6db6320472bc1691ff875a2c50a6a34509578756f30a56594cfe9"
raw = origin.read_bytes()
if sha256(raw).hexdigest() != digest:
    raise ValueError("Baseline hash differs")
source, end = raw.decode("utf-8").rsplit("\nmain(Path(sys.argv[1]))", 1)
if end.strip():
    raise ValueError("Unexpected baseline entrypoint")
ns = {"__file__": str(origin), "__name__": "loader_baseline"}
exec(compile(source, str(origin), "exec"), ns)
api, bind = ns["api"], ns["bind"]
user = ct.WinDLL("user32", use_last_error=True)
kernel = api["K"]
must = api["must"]

class SecurityAttributes(ct.Structure):
    _fields_ = [("length", w.DWORD), ("descriptor", ct.c_void_p), ("inherit", w.BOOL)]

class ObjectFlags(ct.Structure):
    _fields_ = [("inherit", w.BOOL), ("reserved", w.BOOL), ("flags", w.DWORD)]

def main(output):
    create_station = bind(user, "CreateWindowStationW", w.HANDLE, w.LPCWSTR, w.DWORD, w.DWORD, ct.POINTER(SecurityAttributes))
    close_station = bind(user, "CloseWindowStation", w.BOOL, w.HANDLE)
    set_station = bind(user, "SetProcessWindowStation", w.BOOL, w.HANDLE)
    get_station = bind(user, "GetProcessWindowStation", w.HANDLE)
    create_desktop = bind(user, "CreateDesktopW", w.HANDLE, w.LPCWSTR, w.LPCWSTR, ct.c_void_p, w.DWORD, w.DWORD, ct.POINTER(SecurityAttributes))
    close_desktop = bind(user, "CloseDesktop", w.BOOL, w.HANDLE)
    get_desktop = bind(user, "GetThreadDesktop", w.HANDLE, w.DWORD)
    set_desktop = bind(user, "SetThreadDesktop", w.BOOL, w.HANDLE)
    get_tid = bind(kernel, "GetCurrentThreadId", w.DWORD)
    get_info = bind(user, "GetUserObjectInformationW", w.BOOL, w.HANDLE, ct.c_int, ct.c_void_p, w.DWORD, ct.POINTER(w.DWORD))
    convert = bind(api["A"], "ConvertStringSecurityDescriptorToSecurityDescriptorW", w.BOOL, w.LPCWSTR, w.DWORD, ct.POINTER(ct.c_void_p), ct.POINTER(w.DWORD))

    def obj_info(handle, kind, value):
        size = w.DWORD()
        must(get_info(handle, kind, ct.byref(value), ct.sizeof(value), ct.byref(size)))
        return value

    role = "S-1-5-21-18533652-32417123-44882915-" + str(10000 + secrets.randbelow(1000000000))
    restricting = {role, "S-1-1-0", "S-1-5-32-545"}
    descriptor = ct.c_void_p()
    must(convert(f"D:P(A;;GA;;;{api['owner_sid']()})(A;;GA;;;{role})", 1, ct.byref(descriptor), None))
    attrs = SecurityAttributes(ct.sizeof(SecurityAttributes), descriptor, False)
    original_station = get_station()
    original_desktop = get_desktop(get_tid())
    original_name = ns["desktop_name"]()
    unique = "DSGFixture" + secrets.token_hex(12)
    report = {"schema": "BKL046_R18_PRIVATE_DESKTOP_DIAGNOSTIC_V1", "baselineSha256": digest,
              "stations": [], "cases": [], "productionQualified": False, "nativeExecutions": 0}
    cmd = Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe"
    scratch = Path(tempfile.gettempdir()).resolve(strict=True)

    def run_desktop(station_name, label, row):
        previous = get_desktop(get_tid())
        desktop_name = "Test" + secrets.token_hex(12)
        desktop = create_desktop(desktop_name, None, None, 0, 0x201FF, ct.byref(attrs))
        row["desktopWin32"] = ct.get_last_error() if not desktop else 0
        if not desktop:
            return
        try:
            for profile, sids in (("privilegesDisabled", set()), ("restrictedRole", restricting)):
                with ns["restricted"](sids) as token:
                    status = ns["process_case"](token, sids, cmd, ["/d", "/c", "exit", "37"],
                                                scratch, station_name + "\\" + desktop_name)
                report["cases"].append({"station": label, "profile": profile, "status": status})
        finally:
            if get_desktop(get_tid()) == desktop:
                must(set_desktop(previous or original_desktop))
            must(close_desktop(desktop))

    try:
        for label, name in (("named", unique), ("logonDerived", None)):
            station = create_station(name, 1, 0x2037F, ct.byref(attrs))
            error = ct.get_last_error() if not station else 0
            row = {"kind": label, "createWin32": error}
            report["stations"].append(row)
            if station:
                try:
                    row["visible"] = bool(obj_info(station, 1, ObjectFlags()).flags & 1)
                    if row["visible"] or station == original_station:
                        raise ValueError("Created station is interactive or aliases the original")
                    station_name = obj_info(station, 2, ct.create_unicode_buffer(256)).value
                    must(set_station(station))
                    try:
                        run_desktop(station_name, label, row)
                    finally:
                        must(set_station(original_station))
                finally:
                    must(close_station(station))
        row = {"kind": "newDesktopOnCurrentStation"}
        report["stations"].append(row)
        run_desktop(original_name.split("\\", 1)[0], row["kind"], row)
    finally:
        api["free"](descriptor)
    report["restoredCallingProcessDesktop"] = ns["desktop_name"]() == original_name
    if not report["restoredCallingProcessDesktop"]:
        raise RuntimeError("Calling desktop differs")
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        writer.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return



main(Path(sys.argv[1]))
