from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).parent
OBS = "1657d659e99717e8b95061d2d5899ff6dab5fc7bc9485da45acda021f691dde4"


def require(fn, reason):
    try:
        fn()
    except ValueError as exc:
        assert str(exc) == reason
    else:
        raise AssertionError(f"Expected {reason}")


def main(destination):
    observer = HERE/"osserva.py"
    raw = observer.read_bytes()
    assert sha256(raw).hexdigest() == OBS
    lib = {"__file__": str(observer), "__name__": "pjsr_observer_test"}
    exec(compile(raw, str(observer), "exec"), lib)
    component = lib["component"]
    rc = component("BKL046-MARS-PJSR-SCM-ricevuta-v420/ricevuta.py", lib["RECEIPT_PIN"])
    scm = component("BKL046-MARS-PJSR-SCM-client-v389/osserva-servizio.py", lib["SCM_PIN"])
    token = component("BKL046-MARS-PJSR-commissioning-v375/r4_access.py", lib["ACCESS_PIN"])
    state = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
    before = state.read_bytes()
    assert sha256(before).hexdigest() == "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a"
    me = rc["current_process"]()
    scheduler = scm["service_status"]("Schedule")
    assert scheduler["state"] == 4 and scheduler["pid"] > 0
    assert scm["service_status"](lib["SERVICE"]) is None
    require(lambda: lib["observe"]("0"*64, me["bootId"], 1), "PJSR_SCM_OBSERVER_ABSENT")
    p = subprocess.Popen([sys.executable, "-I", "-B", "-S", "-c",
                          "import sys; sys.stdin.buffer.read(1)"],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        with lib["process_handle"](p.pid) as handle:
            observed = lib["telemetry"](handle, p.pid, rc["TelemetryHeader"])
            assert observed["bootId"] == me["bootId"] and observed["session"] == me["session"]
            assert observed["sequence"] != me["sequence"]
            assert lib["image_name"](handle) == Path(sys.executable)
            with lib["process_handle"](me["pid"]) as own:
                assert lib["token_sid"](handle, token) == lib["token_sid"](own, token)
            assert lib["kernel"].WaitForSingleObject(handle, 0) == 258
            p.communicate(input=b"x", timeout=5)
            assert p.returncode == 0 and lib["kernel"].WaitForSingleObject(handle, 500) == 0
            process_exit = lib["ct"].wintypes.DWORD()
            assert lib["kernel"].GetExitCodeProcess(handle, lib["ct"].byref(process_exit)) and process_exit.value == 0
    finally:
        if p.poll() is None:
            p.kill()
            p.communicate(timeout=5)
    live = {"serviceType": 16, "state": 4, "pid": observed["pid"], "winError": 0, "serviceError": 0}
    terminal = {**live, "state": 1, "pid": 0}
    synthetic = {**observed, "session": 0}
    lib["match_identity"](synthetic, lib["SID"], lib["IMAGE"], me["bootId"])
    assert lib["running"](live) == observed["pid"]
    assert lib["stopped"](terminal, synthetic)["process"] == synthetic
    cases = [
        ("priorStoppedState", lambda: lib["stopped"](terminal, None), "PJSR_SCM_OBSERVER_TERMINAL"),
        ("wrongLivePid", lambda: lib["running"](live, observed["pid"]+1), "PJSR_SCM_OBSERVER_LIVE"),
        ("nonzeroScmExit", lambda: lib["stopped"]({**terminal, "winError": 1066}, synthetic), "PJSR_SCM_OBSERVER_TERMINAL"),
        ("nonzeroServiceExit", lambda: lib["stopped"]({**terminal, "serviceError": 13}, synthetic), "PJSR_SCM_OBSERVER_TERMINAL"),
        ("wrongBoot", lambda: lib["match_identity"](synthetic, lib["SID"], lib["IMAGE"], me["bootId"]+1), "PJSR_SCM_OBSERVER_SERVICE_IDENTITY"),
        ("ordinarySession", lambda: lib["match_identity"](observed, lib["SID"], lib["IMAGE"], me["bootId"]), "PJSR_SCM_OBSERVER_SERVICE_IDENTITY"),
        ("wrongImage", lambda: lib["match_identity"](synthetic, lib["SID"], observer, me["bootId"]), "PJSR_SCM_OBSERVER_SERVICE_IDENTITY"),
    ]
    for _, fn, reason in cases:
        require(fn, reason)
    assert state.read_bytes() == before
    report = {"schema": "BKL046_MARS_PJSR_SCM_OBSERVER_FIXTURE_V1",
              "actualScmStatusRead": True, "actualNamedServiceAbsent": True, "actualWitnessExitObserved": True,
              "actualWitnessTokenRead": True, "actualServiceTokenTested": False, "terminalScmSimulation": True,
              "rejected": [name for name, _, _ in cases], "serviceStarted": False,
              "canonicallyAdmitted": False, "pixInsightStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
