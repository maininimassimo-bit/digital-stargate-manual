"""Start the observer before commissioning dispatch, preserving live evidence."""
from concurrent.futures import Future
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
from pathlib import Path
from threading import Thread
from time import monotonic


HERE = Path(__file__).parent
OBS = "1657d659e99717e8b95061d2d5899ff6dab5fc7bc9485da45acda021f691dde4"
PROBE_CONFIG = "f87a5b23f8aaf05be366a4af2eab229f7e615b52f13e761a25a761a16c837fd1"
CONTROL = Path("C:/Program Files/DSG-MARS-PJSR-Transition")
kernel = ct.WinDLL("kernel32", use_last_error=True)
kernel.GetSystemTimePreciseAsFileTime.argtypes = [ct.POINTER(w.FILETIME)]
kernel.GetSystemTimePreciseAsFileTime.restype = None


def now_filetime():
    value = w.FILETIME()
    kernel.GetSystemTimePreciseAsFileTime(ct.byref(value))
    return (value.dwHighDateTime << 32) | value.dwLowDateTime


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def observer(path, component=None):
    raw = Path(path).read_bytes()
    need(sha256(raw).hexdigest() == OBS, "PJSR_PREOBS_SOURCE_PIN")
    source = raw.decode()
    edits = {
        "def observe(configuration_pin, boot_id, seconds=45):":
            "def observe(configuration_pin, boot_id, seconds=45, *, ready):",
        '    deadline = time.monotonic() + seconds\n    while row["state"] == 1':
            '    stopped(row, {"preflight": True})\n    deadline = time.monotonic() + seconds\n    ready()\n    while row["state"] == 1',
        '                return result\n':
            '                return {"observation": result, "observedStopFiletime": clock()}\n',
    }
    for old, new in edits.items():
        need(source.count(old) == 1, "PJSR_PREOBS_SOURCE_STRUCTURE")
        source = source.replace(old, new)
    context = {"__file__": str(path), "__name__": "pjsr_preobserver", "clock": now_filetime}
    exec(compile(source, str(path), "exec"), context)
    if component is not None:
        context["component"] = component
    return context


def run_once(watch, dispatch, *, ready_seconds=5, terminal_seconds=55):
    """Dispatch only after the watcher has verified its initial stopped snapshot.

    Durable single-attempt intent and administrator scope belong to the caller.
    After a possible dispatch, terminal errors are propagated for investigation.
    """
    need(0 < ready_seconds < terminal_seconds <= 65, "PJSR_PREOBS_TIMEOUT_RANGE")
    prepared, completed = Future(), Future()
    deadline = monotonic() + terminal_seconds

    def ready():
        prepared.set_result(now_filetime())

    def collect():
        try:
            observation = watch(ready)
            need(prepared.done(), "PJSR_PREOBS_READINESS_MISSING")
            completed.set_result(observation)
        except Exception as error:
            completed.set_exception(error)
            if not prepared.done():
                prepared.set_exception(error)

    Thread(target=collect, name="PJSR pre-dispatch observer", daemon=True).start()
    try:
        prepared_at = prepared.result(timeout=ready_seconds)
    except TimeoutError as error:
        raise ValueError("PJSR_PREOBS_NOT_READY") from error
    if completed.done():
        completed.result()
        raise ValueError("PJSR_PREOBS_ALREADY_TERMINAL")
    dispatch_at = now_filetime()
    need(monotonic() < deadline and dispatch_at >= prepared_at, "PJSR_PREOBS_CLOCK")
    dispatch()
    remaining = max(0, deadline - monotonic())
    try:
        answer = completed.result(timeout=remaining)
    except TimeoutError as error:
        raise ValueError("PJSR_PREOBS_NO_TERMINAL_EVIDENCE_AFTER_DISPATCH") from error
    observed = answer["observation"]
    stop = answer["observedStopFiletime"]
    created = int(observed["process"]["createdFiletime"])
    need(dispatch_at <= created <= stop <= now_filetime(), "PJSR_PREOBS_ORDER")
    return {"readyFiletime": prepared_at, "dispatchFiletime": dispatch_at, **answer}




def protected_watch(ready):
    from socket import gethostname

    need(gethostname().upper() == "DSG-SHARED" and HERE.resolve() == CONTROL, "PJSR_PREOBS_PROTECTED_SCOPE")
    files = {
        "BKL046-MARS-PJSR-SCM-client-v389/osserva-servizio.py": "osserva-servizio.py",
        "BKL046-MARS-PJSR-SCM-ricevuta-v420/ricevuta.py": "ricevuta.py",
        "BKL046-MARS-PJSR-commissioning-v375/r4_access.py": "r4_access.py",
    }

    def component(relative, expected):
        path = CONTROL / files[relative]
        data = path.read_bytes()
        need(sha256(data).hexdigest() == expected, "PJSR_PREOBS_COMPONENT_PIN")
        ns = {"__file__": str(path), "__name__": "pjsr_protected_observer_component"}
        exec(compile(data, str(path), "exec"), ns)
        return ns

    instance = observer(CONTROL / "osserva.py", component)
    receipt = component("BKL046-MARS-PJSR-SCM-ricevuta-v420/ricevuta.py", instance["RECEIPT_PIN"])
    boot_id = receipt["current_process"]()["bootId"]
    return instance["observe"](PROBE_CONFIG, boot_id, ready=ready)

