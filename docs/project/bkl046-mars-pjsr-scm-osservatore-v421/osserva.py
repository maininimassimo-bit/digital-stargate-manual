"""Read-only observation of the exact SCM bootstrap process through termination."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import re
from socket import gethostname
import sys
import time


HERE = Path(__file__).parent
ROOT = HERE.parent
SERVICE = "DSGMarsPjsrIssuer"
SID = "S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"
CONTROL = Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
IMAGE = CONTROL/"runtime/python/python.exe"
SCM_PIN = "d12b2e4db9adddcb0417e16226e89338bf90f4f9b61dfdcca0e5021de13e4650"
RECEIPT_PIN = "6cd9ff98fb5abd59d3d83ed0ea502229af7d6f381c851f734388d8450bf095f5"
ACCESS_PIN = "541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124"
kernel = ct.WinDLL("kernel32", use_last_error=True)
security = ct.WinDLL("advapi32", use_last_error=True)
ntdll = ct.WinDLL("ntdll")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def component(relative, pin):
    file = ROOT/relative
    raw = file.read_bytes()
    need(sha256(raw).hexdigest() == pin, "PJSR_SCM_OBSERVER_SOURCE_PIN")
    namespace = {"__file__": str(file), "__name__": "pjsr_observer_component"}
    exec(compile(raw, str(file), "exec"), namespace)
    return namespace


for dll, name, args, rest in (
    (kernel, "OpenProcess", [w.DWORD, w.BOOL, w.DWORD], w.HANDLE),
    (kernel, "CloseHandle", [w.HANDLE], w.BOOL),
    (kernel, "WaitForSingleObject", [w.HANDLE, w.DWORD], w.DWORD),
    (kernel, "GetExitCodeProcess", [w.HANDLE, ct.POINTER(w.DWORD)], w.BOOL),
    (kernel, "QueryFullProcessImageNameW", [w.HANDLE, w.DWORD, w.LPWSTR, ct.POINTER(w.DWORD)], w.BOOL),
    (security, "OpenProcessToken", [w.HANDLE, w.DWORD, ct.POINTER(w.HANDLE)], w.BOOL),
    (security, "GetTokenInformation", [w.HANDLE, w.DWORD, ct.c_void_p, w.DWORD, ct.POINTER(w.DWORD)], w.BOOL),
    (ntdll, "NtQueryInformationProcess", [w.HANDLE, w.DWORD, ct.c_void_p, w.DWORD, ct.POINTER(w.DWORD)], ct.c_long),
):
    call = getattr(dll, name)
    call.argtypes, call.restype = args, rest


@contextmanager
def process_handle(pid):
    handle = kernel.OpenProcess(0x101000, False, pid)  # SYNCHRONIZE and query-limited
    if not handle:
        raise ct.WinError(ct.get_last_error())
    try:
        yield handle
    finally:
        kernel.CloseHandle(handle)


def telemetry(handle, pid, structure):
    data = ct.create_string_buffer(65536)
    actual = w.DWORD()
    rc = ntdll.NtQueryInformationProcess(handle, 64, data, len(data), ct.byref(actual))
    need(rc == 0 and ct.sizeof(structure) <= actual.value <= len(data), "PJSR_SCM_OBSERVER_TELEMETRY")
    row = structure.from_buffer(data)
    need(ct.sizeof(structure) <= row.HeaderSize <= actual.value and row.ProcessId == pid
         and row.ProcessSequenceNumber > 0 and row.CreateTime > 0 and row.BootId > 0,
         "PJSR_SCM_OBSERVER_TELEMETRY_SCOPE")
    return {"pid": row.ProcessId, "session": row.SessionId, "bootId": row.BootId,
            "sequence": str(row.ProcessSequenceNumber), "createdFiletime": str(row.CreateTime)}


def token_sid(handle, access):
    token = w.HANDLE()
    if not security.OpenProcessToken(handle, 8, ct.byref(token)):
        raise ct.WinError(ct.get_last_error())
    try:
        length = w.DWORD()
        security.GetTokenInformation(token, 1, None, 0, ct.byref(length))
        layout = access["SidAttributes"]
        need(ct.sizeof(layout) <= length.value <= 65536, "PJSR_SCM_OBSERVER_TOKEN_SIZE")
        data = ct.create_string_buffer(length.value)
        if not security.GetTokenInformation(token, 1, data, length, ct.byref(length)):
            raise ct.WinError(ct.get_last_error())
        return access["sid_text"](layout.from_buffer(data).sid)
    finally:
        kernel.CloseHandle(token)


def image_name(handle):
    name = ct.create_unicode_buffer(32768)
    limit = w.DWORD(len(name))
    if not kernel.QueryFullProcessImageNameW(handle, 0, name, ct.byref(limit)):
        raise ct.WinError(ct.get_last_error())
    return Path(name.value)


def running(row, pid=None):
    need(row is not None and row["serviceType"] == 16 and row["state"] in (2, 4)
         and row["pid"] > 0 and row["winError"] == row["serviceError"] == 0
         and (pid is None or row["pid"] == pid), "PJSR_SCM_OBSERVER_LIVE")
    return row["pid"]


def stopped(row, seen):
    need(seen is not None and row is not None and row["serviceType"] == 16 and row["state"] == 1
         and row["pid"] == 0 and row["winError"] == row["serviceError"] == 0, "PJSR_SCM_OBSERVER_TERMINAL")
    return {"service": SERVICE, "process": seen, "state": "Stopped",
            "exitCode": row["winError"], "serviceExit": row["serviceError"]}


def match_identity(facts, sid, executable, boot_id):
    need(facts["session"] == 0 and facts["bootId"] == boot_id and sid == SID and executable == IMAGE,
         "PJSR_SCM_OBSERVER_SERVICE_IDENTITY")


def observe(configuration_pin, boot_id, seconds=45):
    need(gethostname().upper() == "DSG-SHARED" and re.fullmatch(r"[a-f0-9]{64}", configuration_pin)
         and type(boot_id) is int and boot_id > 0 and 1 <= seconds <= 60, "PJSR_SCM_OBSERVER_SCOPE")
    scm = component("BKL046-MARS-PJSR-SCM-client-v389/osserva-servizio.py", SCM_PIN)
    receipt = component("BKL046-MARS-PJSR-SCM-ricevuta-v420/ricevuta.py", RECEIPT_PIN)
    access = component("BKL046-MARS-PJSR-commissioning-v375/r4_access.py", ACCESS_PIN)
    row = scm["service_status"](SERVICE)
    need(row is not None, "PJSR_SCM_OBSERVER_ABSENT")
    expected = dict(ImagePath=f'"{IMAGE}" -I -S -B "{CONTROL/"service/host_servizio.py"}" {configuration_pin}',
                    ObjectName="NT SERVICE\\"+SERVICE, Type=16, ServiceSidType=3,
                    RequiredPrivileges=["SeChangeNotifyPrivilege"])
    need(scm["configuration"]() == expected, "PJSR_SCM_OBSERVER_CONFIG")
    deadline = time.monotonic() + seconds
    while row["state"] == 1 and time.monotonic() < deadline:
        time.sleep(.025)
        row = scm["service_status"](SERVICE)
        need(row is not None, "PJSR_SCM_OBSERVER_ABSENT")
    need(time.monotonic() < deadline, "PJSR_SCM_OBSERVER_NO_LIVE_SAMPLE")
    pid = running(row)
    with process_handle(pid) as handle:
        seen = telemetry(handle, pid, receipt["TelemetryHeader"])
        match_identity(seen, token_sid(handle, access), image_name(handle), boot_id)
        need(kernel.WaitForSingleObject(handle, 0) == 258, "PJSR_SCM_OBSERVER_NO_LIVE_SAMPLE")
        running(scm["service_status"](SERVICE), pid)
        need(telemetry(handle, pid, receipt["TelemetryHeader"]) == seen, "PJSR_SCM_OBSERVER_PROCESS_DRIFT")
        while time.monotonic() < deadline:
            row = scm["service_status"](SERVICE)
            need(row is not None, "PJSR_SCM_OBSERVER_ABSENT")
            if row["state"] == 1:
                result = stopped(row, seen)
                need(kernel.WaitForSingleObject(handle, 2000) == 0, "PJSR_SCM_OBSERVER_PROCESS_STILL_LIVE")
                code = w.DWORD()
                if not kernel.GetExitCodeProcess(handle, ct.byref(code)):
                    raise ct.WinError(ct.get_last_error())
                need(code.value == 0 and scm["service_status"](SERVICE) == row
                     and scm["configuration"]() == expected, "PJSR_SCM_OBSERVER_TERMINAL_DRIFT")
                return result
            if row["state"] == 3:  # stop-pending may precede the terminal status
                need(row["pid"] == pid and row["serviceType"] == 16
                     and row["winError"] == row["serviceError"] == 0, "PJSR_SCM_OBSERVER_LIVE")
            else:
                running(row, pid)
            time.sleep(.025)
    raise ValueError("PJSR_SCM_OBSERVER_TIMEOUT")


if __name__ == "__main__":
    print(json.dumps(observe(sys.argv[1], int(sys.argv[2])), sort_keys=True, separators=(",", ":")))
