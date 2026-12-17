"""Qualify original handle observation on the exact API-probe session with a witness."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
PINS = {
    "native_held_process.py": "4ec60b1fc2203624871a0492d6b88dc74090cec4735d722e8d46df7146b3462c",
    "probe_original_exit.py":"c9bdbcb4e0abe192a0a80ecd59a17c0f1e96ec3c7281fb03a7d844ed94ea24d2",
    "probe_session.py":"5e7425bbfbbecc03179ca00cf09fbffc412d19eef37d47044abd53e2ae797e21",
}
JOB_PIN = "b597c0d49dd213c405a7f379609bb29932538a4af71c6a2c472b1962cf0ff62e"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def load(name, replacements=(), **globals_):
    path = ROOT / "fonti" / name
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == PINS[name], name)
    text = raw.decode("utf-8")
    for old,new in replacements:
        need(text.count(old) == 1, "Unique type-boundary edit")
        text = text.replace(old,new)
    box = {"__name__":"witness", **globals_}
    exec(compile(text, str(path), "exec"), box)
    return SimpleNamespace(**box)


class JobProcess:
    __slots__ = ("__pid", "__handle", "__thread", "__resumed", "__revoked")

    def __init__(self, info):
        self.__pid, self.__handle, self.__thread = info.pid, info.process, info.thread
        self.__resumed, self.__revoked = False, False

    def mark_resumed(self):
        need(not self.__resumed and not self.__revoked, "Original resume consumed")
        self.__resumed = True

    def revoke(self):
        self.__revoked = True

    @property
    def normal_exit_eligible(self):
        return self.__resumed and not self.__revoked

    @property
    def pid(self):
        return self.__pid

    @property
    def _handle(self):
        return self.__handle

    @property
    def thread(self):
        return self.__thread


def refuse(callback, label):
    try:
        callback()
    except (ValueError, RuntimeError) as error:
        need(label in str(error), ("Wrong refusal", str(error)))
        return
    raise AssertionError("Expected refusal: " + label)


class ReplicaReadLocks:
    def __init__(self, entries, *, guard, progress_guard):
        need(entries == [], "No real source locks in the test")
        self.guard = guard
        self.progress = progress_guard

    def verify(self):
        self.progress()
        self.guard()


def run_case(root, case, api, session_module, held_type, exit_type, baseline_exit_type):
    code = 17 if case == "nonzero" else 0
    script = ("from pathlib import Path; import sys; "
              "Path('effect').touch(exist_ok=False); raise SystemExit(int(sys.argv[1]))")
    if case == "revoked_after_resume":
        script = ("from pathlib import Path; import time; "
                  "Path('ready').touch(exist_ok=False); time.sleep(20); "
                  "Path('effect').touch(exist_ok=False)")
    marker = root / "effect"
    checks = []
    calls = []
    owner = SimpleNamespace(process=None, job=None, resumed=False)

    def verify_scope(stage, value):
        checks.append(stage)
        need(value == scope, "Exact session scope")

    def observe(process, held):
        need(process is owner.process and held.identity() == session.native_identity, "Original process owner")
        return held.observe()

    def spawn(executable, entry, work):
        need(owner.process is None and (executable,entry,work) ==
             (sys.executable,"witness",str(root)), "Single expected witness invocation")
        calls.append("spawn")
        owner.process = JobProcess(api.spawn_suspended(
            owner.job,[sys.executable,"-I","-S","-B","-c",script,str(code)],str(root)))
        handles.callback(api.checked_close,owner.process._handle)
        handles.callback(api.checked_close,owner.process.thread)
        need(api.member_is_bound(owner.process._handle,owner.job), "Created outside own job")
        return owner.process

    def verify_after_capture(process):
        need(session.process is process is owner.process and session.held.identity() == session.native_identity and
             not marker.exists() and not owner.resumed, "Original captured before ResumeThread")
        if case == "custody_lost":
            raise ValueError("FIXTURE_CUSTODY_LOST_BEFORE_RESUME")
        need(api.member_is_bound(process._handle,owner.job), "Job membership lost")
        need(api.resume(process.thread) == 1, "Unexpected suspension count")
        owner.resumed = True
        process.mark_resumed()

    scope = dict(operationRef="1"*32,sessionNonce="2"*32,planSha256="3"*64,implementationSha256="4"*64)
    providers = {name:(lambda *args:None) for name in session_module.PROVIDER_NAMES}
    providers.update(verify_scope=verify_scope,observe_original=observe,
        prepare_once=lambda *_:dict(executable=sys.executable,entry="witness",work=str(root),
                                    lockRows=[],entryPin={},sourceProof={}),
        write_event=lambda name,value:dict(name=name,value=value))
    with ExitStack() as handles:
        owner.job = api.new_job()
        handles.callback(lambda: api.checked_close(owner.job) if owner.job is not None else None)
        session = session_module.ApiProbeSession(scope,budget=SimpleNamespace(require_running=lambda:None,
            check=lambda:None),providers=providers,
            components=dict(spawn_native=spawn,verify_after_capture=verify_after_capture,
                            HeldNativeProcess=held_type,NativeReadLocks=ReplicaReadLocks))
        need(session.prepare_once()["state"] == "PREPARED", "Prepare fixture")
        if case == "custody_lost":
            refuse(session.start_once,"FIXTURE_CUSTODY_LOST_BEFORE_RESUME")
            need(session.state == "HOLD" and session.held is not None and not owner.resumed, "Lost custody state")
            need(session.observe_original()["processObservation"] == "HELD_RUNNING" and not marker.exists(),
                 "Suspended original was not held")
        else:
            need(session.start_once()["state"] == "RUNNING" and owner.resumed, "Start was not observed")
            if case == "revoked_after_resume":
                import time
                deadline = time.monotonic() + 8
                while not (root / "ready").exists():
                    need(time.monotonic() < deadline, "Witness did not reach running barrier")
                    time.sleep(0.02)

        cancelled = case in {"custody_lost", "revoked_after_resume"}
        if cancelled:
            owner.process.revoke()
            api.checked_close(owner.job)
            owner.job = None

        process = owner.process
        held = session.held
        need(api.wait(process._handle,10000) == 0, "Original process did not exit")
        observed = session.observe_original()
        need(observed["processObservation"] == "HELD_EXITED" and observed["identityTrusted"], "Original exit handle")
        facts = exit_type(process,held,held_type)
        if case == "valid":
            result = facts.collect()
            need(result["pid"] == process.pid and result["creationFiletime"] ==
                 session.native_identity["processCreationFileTime"], "Original FILETIME/PID")
        elif cancelled:
            # Empirical Win32 result on this VM, not a portability guarantee.
            need(observed["exitCode"] == 0, "Cancellation exit code differs from reproduced case")
            need(baseline_exit_type(process,held,held_type).collect()["exitCode"] == 0,
                 "Unchanged zero-exit check did not reproduce the ambiguity")
            refuse(facts.collect,"API_PROBE_EXIT_JOB_EXECUTION_REVOKED_OR_NEVER_RESUMED")
        else:
            refuse(facts.collect,"API_PROBE_EXIT_ORIGINAL_ZERO_EXIT_REQUIRED")
        need(marker.exists() is (not cancelled), "Witness effect")
        refuse(session.start_once, "API_PROBE_FAILED_NO_RETRY" if case == "custody_lost" else
               "API_PROBE_START_CONSUMED")
        need(calls == ["spawn"], "Unexpected retry")
        return dict(capturedBeforeResume=True, resumed=owner.resumed, originalExitObserved=True,
                    zeroExitAccepted=case=="valid", observedExitCode=observed["exitCode"],
                    oldZeroCheckAcceptsCancelled=cancelled, effectObserved=marker.exists(), retryRefused=True)


def main():
    report,scratch = map(Path,sys.argv[1:])
    need(scratch.resolve().drive == "O:" and not report.exists(), "Use isolated NTFS and new report")
    job = ROOT / "job_api.py"
    need(sha256(job.read_bytes()).hexdigest() == JOB_PIN,"Win32 job code changed")
    raw = runpy.run_path(str(job))
    wait = raw["bind"]("WaitForSingleObject",raw["w"].DWORD,raw["w"].HANDLE,raw["w"].DWORD)
    api = SimpleNamespace(**raw,wait=wait,checked_close=lambda h:raw["checked"](raw["close"](h)))
    old_guard = "require(type(process) is subprocess.Popen, 'HELD_PROCESS_POPEN_REQUIRED')"
    old_exit = "type(process) is subprocess.Popen and type(held) is held_type"
    held = load("native_held_process.py", (
        ("from tools.pixinsight.local_pilot.broker import require",""),
        (old_guard,"require(type(process) is JobProcess, 'HELD_PROCESS_JOB_HANDLE_REQUIRED')")),
        require=need,JobProcess=JobProcess).HeldNativeProcess
    job_type = (old_exit,"type(process) is JobProcess and type(held) is held_type")
    baseline_exit_type = load("probe_original_exit.py",(job_type,),JobProcess=JobProcess).OriginalExitFacts
    guard_point = "identity=h.identity();before=h.observe()"
    guard = ("need(p.normal_exit_eligible,'JOB_EXECUTION_REVOKED_OR_NEVER_RESUMED');"
             "identity=h.identity();before=h.observe()")
    exit_type = load("probe_original_exit.py",(job_type,(guard_point,guard)),JobProcess=JobProcess).OriginalExitFacts
    session_module = load("probe_session.py")
    refuse(lambda:held(object.__new__(subprocess.Popen)),"HELD_PROCESS_JOB_HANDLE_REQUIRED")
    cases={}
    for mode in ("valid","nonzero","custody_lost","revoked_after_resume"):
        with tempfile.TemporaryDirectory(prefix="DSG-job-original-",dir=scratch) as name:
            cases[mode] = run_case(Path(name),mode,api,session_module,held,exit_type,baseline_exit_type)
    value = dict(schema="BKL046_R17_WIN32_JOB_ORIGINAL_HANDLE_ADAPTER_REPLICA_V1", cases=cases,
                 originalSources=PINS, win32JobApiSha256=JOB_PIN, oldPopenRefusedByJobPath=True,
                 exactApiProbeSessionExecuted=True, providersSimulated=True,
                 canonicalRegistryAccesses=0, nativeAdmissionRequested=False, pixInsightStarted=False)
    with report.open("x",encoding="utf-8") as file:
        json.dump(value,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps(value,sort_keys=True))


if __name__ == "__main__":
    main()
