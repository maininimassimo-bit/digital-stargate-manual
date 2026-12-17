"""Send real console control events to an isolated child with simulated SCM operations."""
import ctypes as ct
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic, sleep


ROOT = Path(__file__).resolve().parent
API = runpy.run_path(str(ROOT / "avvia.py"))
COMMISSIONING = "commissioning-fixture"
COMMAND = "receipt-worker-fixture"
SERVICE = "DSGDecamV4Arb"
DEADLINE = 4
SCOPE = {"role": "arb", "operation": "review", "requestSha256": "a" * 64, "approvalSha256": "b" * 64}


def send_to_isolated_console(event, check):
    pids = (w.DWORD * 2)()
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    if kernel.GetConsoleProcessList(pids, 2) != 1 or pids[0] != os.getpid():
        raise RuntimeError("The test console is not isolated")
    if not kernel.GenerateConsoleCtrlEvent(event, 0):
        raise ct.WinError(ct.get_last_error())
    deadline = monotonic() + DEADLINE
    while monotonic() < deadline:
        try:
            check()
        except ValueError as error:
            assert str(error) == "DECAM_RECEIPT_ACTIVATION_CANCELLED", str(error)
            return
        sleep(.01)
    raise RuntimeError("Console control event not delivered")


def exercise(folder, phase, event):
    helper = API["load"](API["HELPER"])
    actuator = helper["load"](helper["ACTIVATE"])
    configured = COMMISSIONING
    starts = 0
    changes = []

    def observe():
        return {"name": SERVICE, "account": "NT SERVICE\\" + SERVICE,
                "configuredType": 16, "runtimeType": 16, "startMode": 3, "sidType": 3,
                "state": 4 if starts else 1, "pid": 42 if starts else 0,
                "winError": 0, "serviceError": 0, "imagePathSha256": API["digest"](configured.encode())}

    with API["console_cancellation"]() as check:
        def change(value):
            nonlocal configured
            configured = value
            changes.append(value)
            if phase == "before" and value == COMMAND:
                send_to_isolated_console(event, check)

        def start():
            nonlocal starts
            starts += 1
            if phase == "after":
                send_to_isolated_console(event, check)
            if phase == "interrupt":
                raise KeyboardInterrupt

        def response():
            raise AssertionError("A cancelled activation must not consume a response")

        try:
            API["activate"](folder, service=SERVICE, commissioning=API["digest"](COMMISSIONING.encode()),
                            command=COMMAND, scope=SCOPE, observe=observe, image=lambda: configured, change=change,
                            start=start, verify=lambda: None, response=response, save=actuator["durable"], cancel=check)
        except (ValueError, KeyboardInterrupt) as error:
            assert (phase == "interrupt" and isinstance(error, KeyboardInterrupt)) or (
                str(error) == "DECAM_RECEIPT_ACTIVATION_CANCELLED"), repr(error)
        else:
            raise AssertionError("Activation was not interrupted")
    retained = json.loads((folder / "90-retained.json").read_bytes())
    assert retained["cancelled"] and retained["inspectBeforeRetry"]
    assert retained["startCallEntered"] == (phase != "before")
    assert retained["commissioningRestored"] == (phase == "before")
    assert not (folder / "04-stopped.json").exists()
    assert starts == int(phase != "before")
    assert changes == ([COMMAND, COMMISSIONING] if phase == "before" else [COMMAND])
    return {"phase": phase, "event": event, "startCalls": starts, "restored": retained["commissioningRestored"]}


if __name__ == "__main__":
    if len(sys.argv) == 4:
        print(json.dumps(exercise(Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]))))
    else:
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = subprocess.SW_HIDE
        with TemporaryDirectory(prefix="decam-receipt-console-") as work:
            cases = []
            for phase, event in (("before", 0), ("after", 0), ("before", 1), ("after", 1), ("interrupt", -1)):
                folder = Path(work) / f"{phase}-{event}"
                run = subprocess.run([sys.executable, "-I", "-S", "-B", __file__, folder, phase, str(event)],
                                     creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup,
                                     capture_output=True, timeout=12)
                assert run.returncode == 0, run.stderr.decode(errors="replace")
                cases.append(json.loads(run.stdout))
        print(json.dumps({"cases": cases, "actualScmStart": False, "admissionRequested": False,
                          "pixInsightStarted": False}, indent=2))
