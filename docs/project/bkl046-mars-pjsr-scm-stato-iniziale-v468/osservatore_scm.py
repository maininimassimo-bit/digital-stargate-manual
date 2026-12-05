"""Read the probe PID only in SCM RUNNING and scope token inspection to a thread."""
from contextlib import ExitStack, contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
from pathlib import Path
from socket import gethostname
from time import monotonic, sleep


ROOT = Path("C:/Program Files/DSG-MARS-PJSR-Transition")
PROBE = "f87a5b23f8aaf05be366a4af2eab229f7e615b52f13e761a25a761a16c837fd1"
SERVICE_STOPPED, SERVICE_START_PENDING, SERVICE_STOP_PENDING, SERVICE_RUNNING = 1, 2, 3, 4
TOKEN_QUERY, TOKEN_ADJUST_PRIVILEGES = 8, 32
ERROR_NO_TOKEN = 1008
kernel = ct.WinDLL("kernel32", use_last_error=True)
security = ct.WinDLL("advapi32", use_last_error=True)


class Luid(ct.Structure):
    _fields_ = [("low", w.DWORD), ("high", w.LONG)]


class LuidAttributes(ct.Structure):
    _fields_ = [("luid", Luid), ("attributes", w.DWORD)]


class TokenPrivileges(ct.Structure):
    _fields_ = [("count", w.DWORD), ("entry", LuidAttributes)]


class PrivilegeSet(ct.Structure):
    _fields_ = [("count", w.DWORD), ("control", w.DWORD), ("entry", LuidAttributes)]


for dll, name, args, rest in (
    (kernel, "GetCurrentThread", [], w.HANDLE),
    (kernel, "CloseHandle", [w.HANDLE], w.BOOL),
    (security, "OpenThreadToken", [w.HANDLE, w.DWORD, w.BOOL, ct.POINTER(w.HANDLE)], w.BOOL),
    (security, "ImpersonateSelf", [ct.c_int], w.BOOL),
    (security, "RevertToSelf", [], w.BOOL),
    (security, "LookupPrivilegeValueW", [w.LPCWSTR, w.LPCWSTR, ct.POINTER(Luid)], w.BOOL),
    (security, "AdjustTokenPrivileges", [w.HANDLE, w.BOOL, ct.POINTER(TokenPrivileges), w.DWORD,
                                         ct.c_void_p, ct.c_void_p], w.BOOL),
    (security, "PrivilegeCheck", [w.HANDLE, ct.POINTER(PrivilegeSet), ct.POINTER(w.BOOL)], w.BOOL),
):
    call = getattr(dll, name)
    call.argtypes, call.restype = args, rest


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def win32(result):
    if not result:
        raise ct.WinError(ct.get_last_error())


def no_thread_token():
    existing = w.HANDLE()
    if security.OpenThreadToken(kernel.GetCurrentThread(), TOKEN_QUERY, True, ct.byref(existing)):
        kernel.CloseHandle(existing)
        return False
    error = ct.get_last_error()
    if error != ERROR_NO_TOKEN:
        raise ct.WinError(error)
    return True


@contextmanager
def per_thread_privilege(name):
    """Use a private thread impersonation token. No process token is adjusted."""
    need(no_thread_token(), "PJSR_OBSERVER_THREAD_ALREADY_IMPERSONATING")
    luid = Luid()
    win32(security.LookupPrivilegeValueW(None, name, ct.byref(luid)))
    win32(security.ImpersonateSelf(2))
    try:
        token = w.HANDLE()
        win32(security.OpenThreadToken(kernel.GetCurrentThread(), TOKEN_QUERY | TOKEN_ADJUST_PRIVILEGES,
                                       True, ct.byref(token)))
        try:
            requested = TokenPrivileges(1, LuidAttributes(luid, 2))
            ct.set_last_error(0)
            win32(security.AdjustTokenPrivileges(token, False, ct.byref(requested), 0, None, None))
            error = ct.get_last_error()
            if error:
                raise ct.WinError(error)
            required = PrivilegeSet(1, 1, LuidAttributes(luid, 0))
            confirmed = w.BOOL()
            win32(security.PrivilegeCheck(token, ct.byref(required), ct.byref(confirmed)))
            need(bool(confirmed), "PJSR_OBSERVER_PRIVILEGE_NOT_ENABLED")
            yield
        finally:
            kernel.CloseHandle(token)
    finally:
        win32(security.RevertToSelf())
        need(no_thread_token(), "PJSR_OBSERVER_THREAD_TOKEN_NOT_REVERTED")


def debug_scope():
    return per_thread_privilege("SeDebugPrivilege")


def clean_state(row, *, allow_never_started=False):
    need(row is not None, "PJSR_OBSERVER_SERVICE_ABSENT")
    state = row["state"]
    accepted_error = (row["winError"] == 0 or
                      (allow_never_started and state == SERVICE_STOPPED and
                       row["winError"] == 1077))
    need(row["serviceType"] == 16 and row["serviceError"] == 0 and accepted_error,
         "PJSR_OBSERVER_SERVICE_STATUS")
    return state


def wait_running(status, deadline, tick, *, initially_never_started=False):
    pending = False
    while monotonic() < deadline:
        row = status()
        state = clean_state(row, allow_never_started=initially_never_started and not pending)
        if state == SERVICE_STOPPED and initially_never_started:
            need(row["winError"] == 1077, "PJSR_OBSERVER_NO_RUNNING_SAMPLE")
        if state == SERVICE_RUNNING:
            need(row["pid"] > 0, "PJSR_OBSERVER_RUNNING_PID")
            return row["pid"]
        if state == SERVICE_START_PENDING:
            pending = True
        else:
            need(state == SERVICE_STOPPED and not pending, "PJSR_OBSERVER_NO_RUNNING_SAMPLE")
        tick()
    raise ValueError("PJSR_OBSERVER_NO_RUNNING_SAMPLE")


def observe(*, status, configuration, expected, ready, primitives, privilege,
            identify, now, seconds=45, tick=lambda: sleep(.025)):
    initial = status()
    need(1 <= seconds <= 60 and clean_state(initial, allow_never_started=True) == SERVICE_STOPPED
         and configuration() == expected, "PJSR_OBSERVER_INITIAL_STATE")
    # Prove availability before permitting the caller to consume the attempt.
    with privilege():
        pass
    deadline = monotonic() + seconds
    ready()
    pid = wait_running(status, deadline, tick,
                       initially_never_started=initial["winError"] == 1077)
    with ExitStack() as stack:
        with privilege():
            handle = stack.enter_context(primitives["process_handle"](pid))
            facts = identify(handle, pid)
        current = status()
        need(clean_state(current) == SERVICE_RUNNING and current["pid"] == pid
             and primitives["is_live"](handle), "PJSR_OBSERVER_RUNNING_DRIFT")
        while monotonic() < deadline:
            row = status()
            state = clean_state(row)
            if state == SERVICE_STOPPED:
                need(primitives["exited_clean"](handle, max(0, min(2000, int((deadline-monotonic())*1000)))),
                     "PJSR_OBSERVER_PROCESS_EXIT")
                need(clean_state(status()) == SERVICE_STOPPED and configuration() == expected,
                     "PJSR_OBSERVER_TERMINAL_DRIFT")
                return {"observation": {"service": "DSGMarsPjsrIssuer", "state": "Stopped",
                                        "exitCode": 0, "serviceExit": 0, "process": facts},
                        "observedStopFiletime": now()}
            if state == SERVICE_RUNNING:
                need(row["pid"] == pid, "PJSR_OBSERVER_RUNNING_DRIFT")
            else:
                need(state == SERVICE_STOP_PENDING, "PJSR_OBSERVER_UNEXPECTED_STATE")
            tick()
    raise ValueError("PJSR_OBSERVER_TIMEOUT")


def process_checks(kernel_api):
    def is_live(handle):
        return kernel_api.WaitForSingleObject(handle, 0) == 258

    def exited_clean(handle, timeout):
        if kernel_api.WaitForSingleObject(handle, timeout) != 0:
            return False
        code = w.DWORD()
        win32(kernel_api.GetExitCodeProcess(handle, ct.byref(code)))
        return code.value == 0

    return {"is_live": is_live, "exited_clean": exited_clean}


PINS = {
    "osserva.py": "1657d659e99717e8b95061d2d5899ff6dab5fc7bc9485da45acda021f691dde4",
    "osserva-servizio.py": "d12b2e4db9adddcb0417e16226e89338bf90f4f9b61dfdcca0e5021de13e4650",
    "ricevuta.py": "6cd9ff98fb5abd59d3d83ed0ea502229af7d6f381c851f734388d8450bf095f5",
    "r4_access.py": "541106cff25051bff0ccc446f462f176d72a1e797633174cc3d32fc4a8f84124",
    "preosservazione.py": "60ba5e43e08057c1869d189e0db6df9d03fda44d8fb431a9d6cabed9e09e82f9",
}


def component(path, pin):
    content = path.read_bytes()
    need(sha256(content).hexdigest() == pin, "PJSR_OBSERVER_COMPONENT_PIN")
    namespace = {"__file__": str(path), "__name__": "pjsr_handle_observer"}
    exec(compile(content, str(path), "exec"), namespace)
    return namespace


def protected_watch(ready):
    need(gethostname().upper() == "DSG-SHARED" and Path(__file__).parent.resolve() == ROOT,
         "PJSR_OBSERVER_PROTECTED_SCOPE")
    deps = {name: component(ROOT / name, pin) for name, pin in PINS.items()}
    service = deps["osserva-servizio.py"]
    observer = deps["osserva.py"]
    receipt = deps["ricevuta.py"]
    token = deps["r4_access.py"]
    boot = receipt["current_process"]()["bootId"]
    expected = {"ImagePath": f'"{observer["IMAGE"]}" -I -S -B "{observer["CONTROL"] / "service/host_servizio.py"}" {PROBE}',
                "ObjectName": "NT SERVICE\\"+observer["SERVICE"], "Type": 16, "ServiceSidType": 3,
                "RequiredPrivileges": ["SeChangeNotifyPrivilege"]}

    def identify(handle, pid):
        facts = observer["telemetry"](handle, pid, receipt["TelemetryHeader"])
        observer["match_identity"](facts, observer["token_sid"](handle, token), observer["image_name"](handle), boot)
        need(observer["telemetry"](handle, pid, receipt["TelemetryHeader"]) == facts,
             "PJSR_OBSERVER_PROCESS_DRIFT")
        return facts

    primitives = {"process_handle": observer["process_handle"], **process_checks(observer["kernel"])}
    return observe(status=lambda: service["service_status"](observer["SERVICE"]),
                   configuration=service["configuration"], expected=expected, ready=ready,
                   primitives=primitives, privilege=debug_scope, identify=identify,
                   now=deps["preosservazione.py"]["now_filetime"])

