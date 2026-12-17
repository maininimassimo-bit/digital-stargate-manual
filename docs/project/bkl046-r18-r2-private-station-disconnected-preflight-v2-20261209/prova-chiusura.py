"""Replay exceptional control-flow paths without elevation or Win32 objects."""
from contextlib import redirect_stdout
import ctypes as c
from io import StringIO
from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).parent
PINS = {
    "diagnostica.py":"1d8900f6429922261fc5da4b72c877b0d70b1df87639de022d7d66d708adb1bd",
    "attesta.py":"c335e2a32b357840b446398a5ebbab2e7061491d67f8989833a38dba6f11c825",
}


def pinned_scope(name):
    path = ROOT/name
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != PINS[name]:
        raise ValueError(f"Pin differs: {name}")
    scope = dict(__file__=str(path), __name__="station_v2_fault_fixture")
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def negative_marker(helper):
    def invoke(allowed, code, verified):
        def fake_child(*args):
            return dict(marker="", childPid=222, exitCode=code, restrictedListVerified=verified)

        return helper["attest"](fake_child, None, None, set(), None, None, None, 2, "Fixture", "Desk",
                               allow_preinterpreter_denial=allowed)

    accepted = []
    for value in (0xC0000022, 0xC0000142):
        result = invoke(True, value, True)
        if result["interpreterVerified"] or result["userObjectsVerified"]:
            raise ValueError("A preinterpreter denial was treated as successful identity proof")
        accepted.append(value)
    rejected = []
    for label, inputs in (("roleGranted",(False,0xC0000142,True)), ("unexpectedExit",(True,1,True)),
                          ("unknownToken",(True,0xC0000142,False))):
        try:
            invoke(*inputs)
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError(f"Invalid preinterpreter result was accepted: {label}")
    return dict(controlledDenials=accepted, invalidDenialsRejected=rejected)


def broker_cleanup(runner):
    events = []
    pending = iter((258, 0))
    def signal(handle):
        events.append(("signalDenied", handle))
        c.set_last_error(5)
        return False

    def close(handle):
        events.append(("close", handle))
        return True

    def wait(handle, timeout):
        state = next(pending)
        events.append(("wait", handle, timeout, state))
        return state

    codes = iter((259, 259, 0))
    def get_exit(handle, code):
        code._obj.value = next(codes)
        events.append(("processStatus", handle, code._obj.value))
        return True

    def must(value):
        if not value:
            raise OSError("Unsuccessful fixture call")
        return value

    runner["trigger"] = lambda *args: 103
    try:
        runner["run_live"](
            custody=None, manifest=None, installed_access=None, attestation=None, launch_python=None,
            scope=None, pe=None, direct=None, api={"must":must}, template=None,
            new_event=lambda label: {"ready":101, "done":102}[label],
            signal=signal, close=close, wait=wait, wait_any=lambda *args: 1, get_exit=get_exit,
            state=None, test_rights=None, shell=None, bind=None, broker=None,
            names={}, profiles=(), nonce="fixture", owner="", role="", spare="", session=2)
    except OSError as error:
        if error.winerror != 5:
            raise
    else:
        raise ValueError("Failed completion signal was lost")
    expected = [("processStatus",103,259), ("signalDenied",102), ("wait",103,5000,258),
                ("processStatus",103,259), ("wait",103,5000,0), ("processStatus",103,0),
                ("close",103), ("close",102), ("close",101)]
    if events != expected:
        raise ValueError("The exact broker handle was released before terminal observation")
    return dict(doneSignalErrorReported=True, exactBrokerExitObservedBeforeClose=True, events=events)


def main(output):
    helper = pinned_scope("attesta.py")
    runner = pinned_scope("diagnostica.py")
    with redirect_stdout(StringIO()):
        cleanup = broker_cleanup(runner)
    result = dict(schema="BKL046_R18_PRIVATE_STATION_V2_INJECTED_FAILURES_V1",
                  child=negative_marker(helper), broker=cleanup,
                  simulationOnly=True, elevationRequested=False, productionQualified=False, nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
