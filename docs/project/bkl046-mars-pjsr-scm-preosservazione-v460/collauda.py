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


def run(launcher):
    observer = BASE / "BKL046-MARS-PJSR-SCM-osservatore-v421/osserva.py"
    exact = launcher["observer"](observer)
    component = exact["component"]
    rc = component("BKL046-MARS-PJSR-SCM-ricevuta-v420/ricevuta.py", exact["RECEIPT_PIN"])
    token = component("BKL046-MARS-PJSR-commissioning-v375/r4_access.py", exact["ACCESS_PIN"])
    meta = rc["current_process"]()
    config = launcher["PROBE_CONFIG"]
    real_scm = component("BKL046-MARS-PJSR-SCM-client-v389/osserva-servizio.py", exact["SCM_PIN"])
    assert real_scm["service_status"](exact["SERVICE"]) is None
    effects = []

    def fail_if_dispatched():
        effects.append("unexpected")

    refused(lambda: launcher["run_once"](
        lambda ready: exact["observe"](config, meta["bootId"], 1, ready=ready),
        fail_if_dispatched, ready_seconds=.5, terminal_seconds=4), "PJSR_SCM_OBSERVER_ABSENT")
    refused(lambda: launcher["protected_watch"](None), "PJSR_PREOBS_PROTECTED_SCOPE")
    terminal = dict(serviceType=16, state=1, pid=0, winError=0, serviceError=0)
    expected = dict(ImagePath=f'"{exact["IMAGE"]}" -I -S -B "{exact["CONTROL"] / "service/host_servizio.py"}" {config}',
                    ObjectName="NT SERVICE\\"+exact["SERVICE"], Type=16, ServiceSidType=3,
                    RequiredPrivileges=["SeChangeNotifyPrivilege"])
    process = None
    live_reads = 0
    samplings_done = Event()

    def status(_):
        nonlocal live_reads
        if process is None or process.poll() is not None:
            return terminal.copy()
        live_reads += 1
        if live_reads >= 3:
            samplings_done.set()
        return dict(terminal, pid=process.pid, state=4)

    scm = {"service_status": status, "configuration": lambda: expected}
    def route(relative, pin):
        if relative.startswith("BKL046-MARS-PJSR-SCM-client"):
            return scm
        return component(relative, pin)

    tested = launcher["observer"](observer, route)

    def watch(ready):
        return tested["observe"](config, meta["bootId"], 8, ready=ready)

    scm["configuration"] = lambda: dict(expected, Type=32)
    refused(lambda: launcher["run_once"](watch, fail_if_dispatched), "PJSR_SCM_OBSERVER_CONFIG")
    scm["configuration"] = lambda: expected

    def stale_watch(ready):
        return tested["observe"](config, meta["bootId"], 1, ready=ready)

    refused(lambda: launcher["run_once"](stale_watch, lambda: None, ready_seconds=.5, terminal_seconds=4),
            "PJSR_SCM_OBSERVER_NO_LIVE_SAMPLE")
    with exact["process_handle"](meta["pid"]) as current:
        user_sid = exact["token_sid"](current, token)

    def check_fixture_identity(facts, sid, executable, boot):
        assert facts["session"] == meta["session"] and facts["bootId"] == boot == meta["bootId"]
        assert sid == user_sid and executable == Path(sys.executable)

    tested["match_identity"] = check_fixture_identity

    def dispatch():
        nonlocal process
        effects.append("witness")
        process = subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c",
                                    "import sys; sys.stdin.buffer.read(1)"],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert samplings_done.wait(4)
        process.communicate(input=b"x", timeout=4)
        assert process.returncode == 0

    try:
        answer = launcher["run_once"](watch, dispatch, ready_seconds=3, terminal_seconds=12)
        observed = answer["observation"]
        assert effects == ["witness"]
        assert observed["process"]["pid"] == process.pid and observed["state"] == "Stopped"
        assert observed["exitCode"] == observed["serviceExit"] == 0 and live_reads >= 3
        assert answer["readyFiletime"] <= answer["dispatchFiletime"] <= int(
            observed["process"]["createdFiletime"]) <= answer["observedStopFiletime"]
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            process.communicate(timeout=5)

    return {"actualScmMissingRead": True, "actualProcessHandle": True, "actualProcessExit": True,
            "actualFiletimeOrder": True, "fixtureTerminalScm": True,
            "wrongConfigRefusedBeforeDispatch": True, "absentServiceRefusedBeforeDispatch": True,
            "noLiveSampleRefused": True, "protectedPathEnforced": True,
            "serviceStarted": False, "nativeStarted": False}


def main(destination):
    module = HERE / "preosservazione.py"
    raw = module.read_bytes()
    scope = {"__file__": str(module)}
    exec(compile(raw, str(module), "exec"), scope)
    report = run(scope)
    report.update(schema="BKL046_MARS_PRE_DISPATCH_SCM_FIXTURE_V1", moduleSha256=sha256(raw).hexdigest())
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

