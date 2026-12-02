from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from threading import Event


HERE = Path(__file__).parent
BASE = HERE.parent


def refused(call, text):
    try:
        call()
    except ValueError as exc:
        assert str(exc) == text, (str(exc), text)
    else:
        raise AssertionError(text)


class ServiceStatus(dict):
    def __getitem__(self, key):
        if key == "pid" and super().__getitem__("state") != 4:
            raise AssertionError("A PID outside RUNNING was used.")
        return super().__getitem__(key)


def status_row(state, pid, winerror=0):
    return ServiceStatus(state=state, pid=pid, winError=winerror, serviceError=0, serviceType=16)


def qualify_token(lib):
    check = lib["no_thread_token"]
    assert check()
    try:
        with lib["debug_scope"]():
            raise AssertionError("The ordinary token has SeDebugPrivilege.")
    except OSError as exc:
        assert exc.winerror == 1300, exc
    assert check()
    entered, leave = Event(), Event()

    def worker():
        with lib["per_thread_privilege"]("SeChangeNotifyPrivilege"):
            assert not check()
            refused(lambda: lib["per_thread_privilege"]("SeChangeNotifyPrivilege").__enter__(),
                    "PJSR_OBSERVER_THREAD_ALREADY_IMPERSONATING")
            entered.set()
            assert leave.wait(5)
        return check()

    with ThreadPoolExecutor(max_workers=1) as pool:
        handle = pool.submit(worker)
        try:
            assert entered.wait(5)
            assert check()
        finally:
            leave.set()
        assert handle.result(timeout=5) and check()


def actual_witness(lib, observer, receipt, access, launch, exit_code, *, reject=False):
    stop_pending_seen = Event()
    process = None
    samples = 0
    running_reads = 0
    seen = []
    own = receipt["current_process"]()
    with observer["process_handle"](own["pid"]) as current:
        user_sid = observer["token_sid"](current, access)
    expected = {"fixture": True}

    def status():
        nonlocal samples, running_reads
        if process is None:
            return status_row(1, 0xBAD, 1077)
        if process.poll() is not None:
            return status_row(1, 0xCAFE)
        samples += 1
        if samples == 1:
            return status_row(2, 0xBAD)
        if samples < 5:
            running_reads += 1
            return status_row(4, process.pid)
        stop_pending_seen.set()
        return status_row(3, 0xBEEF)

    def identify(handle, pid):
        assert not lib["no_thread_token"]()
        assert running_reads == 1
        facts = observer["telemetry"](handle, pid, receipt["TelemetryHeader"])
        assert facts["session"] == own["session"] and facts["bootId"] == own["bootId"]
        assert observer["image_name"](handle) == Path(sys.executable)
        assert observer["token_sid"](handle, access) == user_sid
        seen.append(pid)
        return facts

    primitives = {"process_handle": observer["process_handle"], **lib["process_checks"](observer["kernel"])}

    def watch(ready):
        try:
            return lib["observe"](status=status, configuration=lambda: expected, expected=expected, ready=ready,
                                  primitives=primitives, privilege=lambda: lib["per_thread_privilege"]("SeChangeNotifyPrivilege"),
                                  identify=identify, now=launch["now_filetime"], seconds=8)
        finally:
            assert lib["no_thread_token"]()

    def dispatch():
        nonlocal process
        assert lib["no_thread_token"]()
        process = subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c",
                                    "import sys; sys.stdin.buffer.read(1); raise SystemExit(int(sys.argv[1]))",
                                    str(exit_code)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert stop_pending_seen.wait(5)
        process.communicate(input=b"x", timeout=5)
        assert process.returncode == exit_code

    def execute():
        return launch["run_once"](watch, dispatch, ready_seconds=4, terminal_seconds=12)

    try:
        if reject:
            refused(execute, "PJSR_OBSERVER_PROCESS_EXIT")
        else:
            result = execute()
            assert result["observation"]["process"]["pid"] == process.pid
            assert result["observation"]["exitCode"] == 0
        assert seen == [process.pid] and stop_pending_seen.is_set()
    finally:
        if process and process.poll() is None:
            process.kill()
            process.communicate(timeout=5)


def main(destination):
    module = HERE / "osservatore_scm.py"
    source = module.read_bytes()
    lib = {"__file__": str(module)}
    exec(compile(source, str(module), "exec"), lib)
    component = lib["component"]
    paths = {
        "osserva.py": "BKL046-MARS-PJSR-SCM-osservatore-v421/osserva.py",
        "ricevuta.py": "BKL046-MARS-PJSR-SCM-ricevuta-v420/ricevuta.py",
        "r4_access.py": "BKL046-MARS-PJSR-commissioning-v375/r4_access.py",
        "preosservazione.py": "BKL046-MARS-PJSR-SCM-preosservazione-v460/preosservazione.py",
        "osserva-servizio.py": "BKL046-MARS-PJSR-SCM-client-v389/osserva-servizio.py"
    }
    deps = {name: component(BASE / path, lib["PINS"][name]) for name, path in paths.items()}
    active = deps["r4_access.py"]["STATE"] / "active.json"
    before = sha256(active.read_bytes()).hexdigest()
    assert before == "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
    before_scm = dict(deps["osserva-servizio.py"]["service_status"]("DSGMarsPjsrIssuer"))
    assert before_scm["state"] == 1 and before_scm["winError"] == 1077
    qualify_token(lib)
    prepared = []
    def unavailable(ready):
        return lib["observe"](status=lambda: status_row(1, 0xBAD), configuration=lambda: {},
                              expected={}, ready=ready, primitives={}, privilege=lib["debug_scope"],
                              identify=None, now=None, seconds=2)
    try:
        deps["preosservazione.py"]["run_once"](unavailable, lambda: prepared.append("dispatched"),
                                             ready_seconds=1, terminal_seconds=4)
    except OSError as exc:
        assert exc.winerror == 1300 and not prepared
    else:
        raise AssertionError("The missing privilege must stop dispatch.")
    refused(lambda: lib["protected_watch"](None), "PJSR_OBSERVER_PROTECTED_SCOPE")
    from time import monotonic
    pending = iter((status_row(2, 0xBAD), status_row(1, 0xFACE)))
    refused(lambda: lib["wait_running"](lambda: next(pending), monotonic()+1, lambda: None),
            "PJSR_OBSERVER_NO_RUNNING_SAMPLE")
    refused(lambda: lib["wait_running"](lambda: status_row(4, 0), monotonic()+1, lambda: None),
            "PJSR_OBSERVER_RUNNING_PID")
    args = (lib, deps["osserva.py"], deps["ricevuta.py"], deps["r4_access.py"], deps["preosservazione.py"])
    actual_witness(*args, 0)
    actual_witness(*args, 17, reject=True)
    assert sha256(active.read_bytes()).hexdigest() == before
    # Synthetic SCM status, exercised before and after the first transition.
    def poll(rows, initial=True):
        sequence = iter(rows)
        return lib["wait_running"](lambda: next(sequence), monotonic()+1, lambda: None,
                                   initially_never_started=initial)

    assert poll([status_row(1, -1, 1077), status_row(1, -1, 1077),
                 status_row(2, -1), status_row(4, 321)]) == 321
    assert poll([status_row(1, -1, 1077), status_row(4, 321)]) == 321
    refused(lambda: poll([status_row(1, -1, 1077)], initial=False),
            "PJSR_OBSERVER_SERVICE_STATUS")
    refused(lambda: poll([status_row(1, -1, 1077), status_row(1, -1)]),
            "PJSR_OBSERVER_NO_RUNNING_SAMPLE")
    refused(lambda: poll([status_row(2, -1), status_row(1, -1, 1077)]),
            "PJSR_OBSERVER_SERVICE_STATUS")
    for state in (2, 3, 4):
        refused(lambda: lib["clean_state"](status_row(state, -1, 1077), allow_never_started=True),
                "PJSR_OBSERVER_SERVICE_STATUS")
    refused(lambda: lib["clean_state"](status_row(1, -1, 1077)),
            "PJSR_OBSERVER_SERVICE_STATUS")
    invalid = status_row(1, -1, 1077)
    invalid["serviceError"] = 1
    refused(lambda: lib["clean_state"](invalid, allow_never_started=True),
            "PJSR_OBSERVER_SERVICE_STATUS")
    assert before_scm == dict(deps["osserva-servizio.py"]["service_status"]("DSGMarsPjsrIssuer"))
    report = {"schema": "BKL046_MARS_RUNNING_PID_AND_THREAD_PRIVILEGE_FIXTURE_V1",
              "moduleSha256": sha256(source).hexdigest(),
              "ordinaryDebugRejectedWin32": 1300, "missingPrivilegeBlockedDispatch": True, "actualImpersonationAndRevert": True,
              "otherThreadUnaffected": True, "nestedScopeRejected": True,
              "nativeProcessIdentityAndExitTested": True, "nonzeroProcessExitRejected": True,
              "pendingAndStoppedPidNotConsulted": True, "missingRunningSampleRejected": True,
              "fresh1077GuardsTested": True, "registeredScmStatusUnchanged": True,
              "actualSession0ServiceTested": False, "actualElevatedDebugTested": False,
              "scmLifecycleSimulated": True, "serviceStarted": False, "nativeStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

