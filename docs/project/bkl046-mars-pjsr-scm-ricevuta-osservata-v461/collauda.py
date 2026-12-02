from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Event


HERE = Path(__file__).parent
BASE = HERE.parent
PINS = {
    "observer": "60ba5e43e08057c1869d189e0db6df9d03fda44d8fb431a9d6cabed9e09e82f9",
    "binder": "c885ef5a73affff047a0abe2741df7012497c70c8c28e36ee3642ca01a5990f8",
    "rc": "6cd9ff98fb5abd59d3d83ed0ea502229af7d6f381c851f734388d8450bf095f5",
}


def load(path, pin=None):
    raw = path.read_bytes()
    if pin:
        assert sha256(raw).hexdigest() == pin
    scope = {"__file__": str(path), "__name__": "pjsr_fixture"}
    exec(compile(raw, str(path), "exec"), scope)
    return raw, scope


def run_case(root, scenario, lib, observer, native, binder, receipt):
    control, private = root / "probe", root / "evidence"
    control.mkdir()
    private.mkdir()
    (control / "probe-output").mkdir()
    result = control / lib["TARGET_RESULT"]
    intent = control / "start-intent.json"
    entropy = root / "witness-only"
    stamp = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "0Z")
    attempt = {"schema": "BKL046_PJSR_PROBE_START_INTENT_V1", "host": binder["HOST"], "service": binder["SERVICE"],
               "commissioningManifestSha256": binder["PROBE"], "activeSha256": binder["ACTIVE"], "startedNotBeforeUtc": stamp}
    intent.write_text(json.dumps(attempt), encoding="utf-8")
    report = {"schema": "BKL046_MARS_PJSR_SERVICE_COMMISSIONING_V1", "allR4WritesDenied": True,
              "canonicallyAdmitted": False, "pixInsightStarted": False,
              "r4ReadOnly": {"activeSha256": binder["ACTIVE"]}}
    before = intent.read_bytes()
    boot_id = receipt["current_process"]()["bootId"]
    seen = Event()
    spawned = Event()
    terminal = Event()
    process = None
    effects = []

    def watch(ready):
        if scenario == "not_ready":
            raise ValueError("fixture absent")
        ready()
        assert spawned.wait(5)
        with native["process_handle"](process.pid) as handle:
            facts = native["telemetry"](handle, process.pid, receipt["TelemetryHeader"])
            assert native["kernel"].WaitForSingleObject(handle, 0) == 258
            seen.set()
            assert native["kernel"].WaitForSingleObject(handle, 5000) == 0
            assert terminal.wait(3)
            stop = observer["now_filetime"]()
        if scenario == "observation_lost":
            raise ValueError("fixture uncertainty")
        if scenario != "ordinary_session":
            facts["session"] = 0  # Synthetic SCM Session 0 classification; actual process and times.
        return {"observation": {"service": binder["SERVICE"], "state": "Stopped",
                                "exitCode": 0, "serviceExit": 0, "process": facts},
                "observedStopFiletime": stop}

    def dispatch():
        nonlocal process
        effects.append("oneDispatch")
        assert (private / lib["DISPATCH"]).exists()
        script = "from pathlib import Path; import sys; sys.stdin.buffer.read(1); Path(sys.argv[1]).write_bytes(Path(sys.argv[2]).read_bytes())"
        entropy.write_text(json.dumps(report), encoding="utf-8")
        process = subprocess.Popen([sys.executable, "-I", "-S", "-B", "-c", script, str(result), str(entropy)],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        spawned.set()
        try:
            assert seen.wait(4)
            process.communicate(input=b"x", timeout=5)
            assert process.returncode == 0
        finally:
            terminal.set()

    def after(earliest):
        assert earliest == stamp and effects == ["oneDispatch"]
        if scenario == "drift":
            intent.write_bytes(before+b" ")
        return {"mode": "After", "filesVerified": 800, "canonicalUnchanged": True, "serviceStopped": True,
                "started": False, "resultSha256": ("0"*64 if scenario == "bad_readback" else
                                                   sha256(result.read_bytes()).hexdigest())}

    def invoke(action):
        return lib["run"](control, private, binder=binder, runner=observer["run_once"], watch=watch,
                          dispatch=action, after=after, create_file=lambda path: path.open("xb"),
                          read_file=lambda path: path.read_bytes(), boot_id=boot_id)

    errors = {"not_ready": "fixture absent", "observation_lost": "fixture uncertainty",
              "ordinary_session": "PJSR_PROBE_PROCESS", "drift": "PJSR_ONE_RUN_INTENT_DRIFT",
              "bad_readback": "PJSR_PROBE_INDEPENDENT_READBACK"}
    def refuse_reentry():
        try:
            invoke(lambda: effects.append("repeated"))
        except FileExistsError as exc:
            assert Path(str(exc)) == private / lib["DISPATCH"]
        else:
            raise AssertionError("Previous dispatch was not retained")

    try:
        try:
            record = invoke(dispatch)
        except ValueError as exc:
            assert str(exc) == errors[scenario], (scenario, repr(exc))
            assert not (private / lib["EVIDENCE"]).exists()
            if scenario != "not_ready":
                assert effects == ["oneDispatch"]
                refuse_reentry()
            else:
                assert not effects and not (private / lib["DISPATCH"]).exists()
        else:
            assert scenario == "success"
            proof = Path(record["receipt"]).read_bytes()
            assert sha256(proof).hexdigest() == record["probeTerminalSha256"]
            assert binder["decode"](proof)["attemptSha256"] == sha256(before).hexdigest()
            assert effects == ["oneDispatch"]
            refuse_reentry()
            assert Path(record["receipt"]).read_bytes() == proof
    finally:
        if process and process.poll() is None:
            process.kill()
            process.communicate(timeout=5)


def main(destination):
    module, lib = load(HERE / "ricevuta_osservata.py")
    _, observer = load(BASE / "BKL046-MARS-PJSR-SCM-preosservazione-v460/preosservazione.py", PINS["observer"])
    _, binder = load(BASE / "BKL046-MARS-PJSR-SCM-prova-terminale-v429/lega.py", PINS["binder"])
    _, receipt = load(BASE / "BKL046-MARS-PJSR-SCM-ricevuta-v420/ricevuta.py", PINS["rc"])
    native = observer["observer"](BASE / "BKL046-MARS-PJSR-SCM-osservatore-v421/osserva.py")
    cases = ["success", "not_ready", "observation_lost", "ordinary_session", "drift", "bad_readback"]
    for case in cases:
        with tempfile.TemporaryDirectory(prefix="probe-evidence-", dir=HERE) as name:
            run_case(Path(name).resolve(), case, lib, observer, native, binder, receipt)
    result = {"schema": "BKL046_MARS_OBSERVED_PROBE_RECEIPT_FIXTURE_V1",
              "moduleSha256": sha256(module).hexdigest(), "cases": cases,
              "realWitnessWithNativeFiletimes": True, "simulatedScmAndSession0": True,
              "actualReceiptCreatedExclusively": True, "duplicateDispatchRejected": True,
              "noReceiptOnUncertainOrFailedProof": True, "productionAclQualified": False,
              "scmChanged": False, "nativeStarted": False}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])

