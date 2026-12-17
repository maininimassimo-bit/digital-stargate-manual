"""Run ordinary test witnesses while a one-shot broker holds private stations."""
import base64
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
from time import sleep


ROOT = Path(__file__).parent
O = Path("O:/")
PAIR = O / "BKL046-R18-R2-Diagnosi-Permessi-Desktop-20261209/diagnostica.py"
DIRECT = O / "BKL046-R18-R2-Diagnosi-LoadLibrary-20261209/diagnostica.py"
MINIMAL = O / "BKL046-R18-R2-Diagnosi-Eseguibile-Minimo-v2-20261209/diagnostica.py"
CUSTODY = O / "BKL046-R18-R2-Custodia-Runtime-Broker-20261209/custodia.py"
CUSTODY_FIXTURE = CUSTODY.with_name("diagnostica.py")
IDENTITY_FIXTURE = O / "BKL046-R18-R2-Attestazione-Desktop-Figlio-20261209/diagnostica.py"
PYTHON = Path(r"C:\Program Files\DSG-MARS-v12-Signer\python\python.exe")
AUTHORITY = "7ba5be35461540513c29708a704db38bf568cb8b73a79b8e3651d3f79e29a2f9"


class ShellExecuteInfo(c.Structure):
    _fields_ = [
        ("size", w.DWORD), ("mask", w.ULONG), ("window", w.HWND),
        ("verb", w.LPCWSTR), ("file", w.LPCWSTR), ("parameters", w.LPCWSTR),
        ("directory", w.LPCWSTR), ("show", c.c_int), ("instance", w.HINSTANCE),
        ("id_list", c.c_void_p), ("class_name", w.LPCWSTR), ("class_key", w.HKEY),
        ("hotkey", w.DWORD), ("monitor", w.HANDLE), ("process", w.HANDLE),
    ]


def verified(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def execute(path, raw):
    scope = dict(__file__=str(path), __name__="station_case")
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def trigger(shell, bind, broker, nonce, owner, role, spare, session):
    elevate = bind(shell, "ShellExecuteExW", w.BOOL, c.POINTER(ShellExecuteInfo))
    payload = base64.b64encode(broker).decode("ascii")
    code = "exec(compile(__import__('base64').b64decode('" + payload + "'), '<pinned station broker>', 'exec'))"
    arguments = subprocess.list2cmdline(["-I", "-S", "-B", "-c", code, nonce, owner, role, spare, str(session)])
    if len(arguments) > 16000:
        raise ValueError("Argument length exceeds the fixture bound")
    info = ShellExecuteInfo()
    info.size = c.sizeof(info)
    info.mask = 0x40 | 0x100 | 0x400
    info.verb = "runas"
    info.file = str(PYTHON)
    info.parameters = arguments
    info.directory = str(Path(os.environ["SystemRoot"]) / "System32")
    info.show = 0
    if not elevate(c.byref(info)):
        raise c.WinError(c.get_last_error())
    if not info.process:
        raise RuntimeError("Unable to bind the elevated broker to a process handle")
    return info.process


def positive_control(path):
    child = subprocess.run([str(path), "-I", "-S", "-B", "-c",
                            "import json,ctypes,hashlib; print('RETAINED_RUNTIME_OK')"],
                           cwd=path.parent, check=True, capture_output=True, timeout=12)
    if child.stdout.strip() != b"RETAINED_RUNTIME_OK" or child.stderr:
        raise ValueError("Ordinary runtime did not emit the agreed marker")


def local_child_controls(plan, temp_root):
    source = verified(IDENTITY_FIXTURE, plan["pins"]["identityFixture"]).decode()
    marker = next(line for line in source.splitlines() if line.startswith("AUTHORITY = "))
    expected = 'AUTHORITY = "e03beb5dcc66239778059dc5e695051aabacc0b67536cc9e11753c1cbb2175ce"'
    if marker != expected or source.count(marker) != 1:
        raise ValueError("Frozen attestation fixture boundary differs")
    child = execute(ROOT / "diagnostica.py", source.replace(marker, f"AUTHORITY = {AUTHORITY!r}"))
    report = temp_root / "child-controls.json"
    child["main"](report)
    data = json.loads(report.read_bytes())
    for row in data["records"]:
        proof = row["result"]
        if row["profile"] == "control" and (not proof["userObjectsVerified"]
                or proof["nativeLibraries"] != {"gdi32.dll":0, "ole32.dll":0}):
            raise ValueError("Local station/DLL control failed")
    return data


def write_report(output, value):
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(value, writer, sort_keys=True, indent=2)
        writer.write("\n")


def main(output, preflight):
    if os.environ.get("COMPUTERNAME", "").casefold() != "dsg-shared" or os.environ.get("USERNAME", "").casefold() != "dsgsetup":
        raise RuntimeError("Wrong VM or ordinary account")
    plan = json.loads(verified(ROOT / "protocollo.json", AUTHORITY))
    pins = plan["pins"]
    broker = verified(ROOT / "broker.py", pins["broker"])
    verified(PYTHON, pins["python"])
    compile(broker, "<pinned broker>", "exec")
    pair = execute(PAIR, verified(PAIR, pins["pair"]))
    scope = pair["load_baseline"]("8153d40645d6db6320472bc1691ff875a2c50a6a34509578756f30a56594cfe9")
    direct = execute(DIRECT, verified(DIRECT, pins["direct"]))
    pe = execute(MINIMAL, verified(MINIMAL, pins["minimal"]))
    custody = execute(CUSTODY, verified(CUSTODY, pins["custody"]))
    boundary = execute(CUSTODY_FIXTURE, verified(CUSTODY_FIXTURE, pins["custodyFixture"]))
    manifest = custody["installed_manifest"]()
    helper = ROOT / "attesta.py"
    attestation = execute(helper, verified(helper, plan["attestation"]))
    launch_python = attestation["load_stdio"]()
    journal_path = ROOT / "registro-fixture.py"
    journal = execute(journal_path, verified(journal_path, pins["journalFixture"]))
    api, bind = scope["api"], scope["bind"]
    must = api["must"]
    kernel = api["K"]
    user = c.WinDLL("user32", use_last_error=True, winmode=0x800)
    shell = c.WinDLL("shell32", use_last_error=True, winmode=0x800)
    session_id = w.DWORD()
    must(bind(kernel, "ProcessIdToSessionId", w.BOOL, w.DWORD, c.POINTER(w.DWORD))(os.getpid(), c.byref(session_id)))
    if session_id.value == 0:
        raise RuntimeError("Ordinary fixture cannot run in Session 0")
    wts = c.WinDLL("wtsapi32", use_last_error=True, winmode=0x800)
    query_wts = bind(wts, "WTSQuerySessionInformationW", w.BOOL, w.HANDLE, w.DWORD, c.c_int,
                     c.POINTER(c.c_void_p), c.POINTER(w.DWORD))
    free_wts = bind(wts, "WTSFreeMemory", None, c.c_void_p)
    connection, length = c.c_void_p(), w.DWORD()
    must(query_wts(None, session_id.value, 8, c.byref(connection), c.byref(length)))
    try:
        if length.value != c.sizeof(w.DWORD):
            raise RuntimeError("Unexpected connection-state size")
        connection_state = c.cast(connection, c.POINTER(w.DWORD)).contents.value
    finally:
        free_wts(connection)
    event = bind(kernel, "CreateEventW", w.HANDLE, c.c_void_p, w.BOOL, w.BOOL, w.LPCWSTR)
    signal = bind(kernel, "SetEvent", w.BOOL, w.HANDLE)
    close = bind(kernel, "CloseHandle", w.BOOL, w.HANDLE)
    wait = bind(kernel, "WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD)
    wait_any = bind(kernel, "WaitForMultipleObjects", w.DWORD, w.DWORD, c.POINTER(w.HANDLE), w.BOOL, w.DWORD)
    get_exit = bind(kernel, "GetExitCodeProcess", w.BOOL, w.HANDLE, c.POINTER(w.DWORD))
    open_station = bind(user, "OpenWindowStationW", w.HANDLE, w.LPCWSTR, w.BOOL, w.DWORD)
    close_station = bind(user, "CloseWindowStation", w.BOOL, w.HANDLE)
    get_info = bind(user, "GetUserObjectInformationW", w.BOOL, w.HANDLE, c.c_int, c.c_void_p,
                    w.DWORD, c.POINTER(w.DWORD))
    get_security = bind(user, "GetUserObjectSecurity", w.BOOL, w.HANDLE, c.POINTER(w.DWORD), c.c_void_p,
                        w.DWORD, c.POINTER(w.DWORD))
    duplicate = bind(api["A"], "DuplicateToken", w.BOOL, w.HANDLE, c.c_int, c.POINTER(w.HANDLE))
    access = bind(api["A"], "AccessCheck", w.BOOL, c.c_void_p, w.HANDLE, w.DWORD, c.POINTER(pair["Mapping"]),
                  c.c_void_p, c.POINTER(w.DWORD), c.POINTER(w.DWORD), c.POINTER(w.BOOL))

    class Flags(c.Structure):
        _fields_ = [("inherit", w.BOOL), ("reserved", w.BOOL), ("flags", w.DWORD)]

    def state(name, allowed):
        read_control, read_attributes = 0x20000, 0x0002
        desired_access = read_control | read_attributes if allowed else read_control
        station = open_station(name, False, desired_access)
        if not station:
            error = c.get_last_error()
            if not allowed and error == 2:
                return None
            raise c.WinError(error)
        try:
            if not allowed:
                raise ValueError("Temporary station unexpectedly exists")
            flags, length, part = Flags(), w.DWORD(), w.DWORD(7)
            must(get_info(station, 1, c.byref(flags), c.sizeof(flags), c.byref(length)))
            if flags.flags & 1:
                raise ValueError("Station unexpectedly interactive")
            if get_security(station, c.byref(part), None, 0, c.byref(length)) or c.get_last_error() != 122:
                raise ValueError("Failed to determine the private security descriptor size")
            if not 1 <= length.value <= 4096:
                raise ValueError("Unexpected descriptor length")
            sd = c.create_string_buffer(length.value)
            must(get_security(station, c.byref(part), sd, c.sizeof(sd), c.byref(length)))
            return sd
        finally:
            must(close_station(station))

    def test_rights(sd, token):
        impersonation = w.HANDLE()
        must(duplicate(token, 2, c.byref(impersonation)))
        try:
            result = {}
            mapping = pair["Mapping"](0x20103, 0x2000C, 0x20060, 0xF016F)
            for name, mask in pair["STATION_MASKS"].items():
                privileges = c.create_string_buffer(4096)
                length, granted, allowed = w.DWORD(c.sizeof(privileges)), w.DWORD(), w.BOOL()
                must(access(sd, impersonation, mask, c.byref(mapping), privileges,
                            c.byref(length), c.byref(granted), c.byref(allowed)))
                result[name] = bool(allowed.value)
            return result
        finally:
            must(close(impersonation))

    nonce = secrets.token_hex(16)
    owner = api["owner_sid"]()
    role, spare = ("S-1-5-21-18533652-32417123-44882915-" + str(10000+secrets.randbelow(1000000000))
                   for _ in range(2))
    names = {label: "DSGFixture" + nonce + suffix for label, suffix in (("roleGranted","B"), ("roleAbsent","A"))}
    profiles = (("control", set()), ("restricted", {role, "S-1-1-0", "S-1-5-32-545"}))
    if role == spare or not all(state(name, False) is None for name in names.values()):
        raise ValueError("Fixture identities collide")
    for profile, sids in profiles:
        with scope["restricted"](sids) as token:
            scope["assert_lists"](token, sids)
    installed_access = boundary["installed_directory_boundary"](custody, PYTHON.parent, manifest)
    if preflight:
        with custody["guard"](PYTHON.parent, manifest) as verify_runtime:
            positive_control(PYTHON)
            verify_runtime()
        with pe["scratch_directory"](Path(tempfile.gettempdir()).resolve(strict=True)) as temp_root:
            controls = local_child_controls(plan, temp_root)
        result = dict(schema="BKL046_R18_PRIVATE_STATION_RETAINED_PREFLIGHT_V6_R4",
                      protocolSha256=AUTHORITY, session=session_id.value, connectionState=connection_state,
                      runtimeFilesHeld=len(manifest["files"]), runtimeReadbackMatched=True,
                      directoryAccess=installed_access, childControls=controls,
                      elevationRequested=False, elevatedBrokerTested=False, separateStationTested=False,
                      productionQualified=False, nativeExecutions=0)
        if output is not None:
            write_report(output, result)
        print(json.dumps(dict(preflight=True, session=session_id.value, connectionState=connection_state,
                              runtimeFilesHeld=len(manifest["files"]), localChildControls=len(controls["records"]),
                              elevationRequested=False, separateStationTested=False)), flush=True)
        return

    if connection_state != 0:
        raise RuntimeError(f"Interactive Windows session is disconnected or inactive: {connection_state}")

    def new_event(label):
        handle = must(event(None, True, False, f"Local\\DSG-R18-{label}-{nonce}"))
        if c.get_last_error() == 183:
            must(close(handle))
            raise ValueError("Temporary event already exists")
        return handle

    with custody["guard"](PYTHON.parent, manifest) as verify_runtime:
        result = run_live(custody, manifest, installed_access, attestation, launch_python,
                          scope, pe, direct, api, pe["witness"]("kernel32.dll", "ExitProcess"),
                          new_event, signal, close, wait, wait_any, get_exit, state, test_rights, shell, bind,
                          broker, names, profiles, nonce, owner, role, spare, session_id.value, journal)
        verify_runtime()
    write_report(output, dict(result, retainedRuntimeReadbackMatched=True))
    if (result["synchronousCreationRefusal"] is not None or result["brokerSignalFailed"]
            or not (result["journalWitness"] or {}).get("passed")):
        raise SystemExit(2)


class MatrixCreationRefusal(RuntimeError):
    def __init__(self, profile, station, winerror):
        self.evidence = dict(profile=profile, station=station, api="CreateProcessAsUserW",
                             winerror=winerror, childCreated=False, interpreterVerified=False,
                             userObjectsVerified=False)
        super().__init__("Child matrix stopped after synchronous creation refusal")


def wait_for_broker(process, wait, get_exit, pause, notice):
    # Keep the original process handle throughout. The broker never returns STILL_ACTIVE.
    completed, cycles, timeouts = w.DWORD(), 0, 0
    wait_errors, status_errors, inconsistent = {}, {}, 0
    notice_error = None
    while True:
        c.set_last_error(0)
        state = wait(process, 5000)
        if state == 258:
            timeouts += 1
        elif state != 0:
            failure = c.get_last_error() if state == 0xFFFFFFFF else 0
            key = f"{state}/{failure}"
            wait_errors[key] = wait_errors.get(key, 0) + 1
        c.set_last_error(0)
        observed = get_exit(process, c.byref(completed))
        if observed and completed.value != 259:
            return dict(exitCode=completed.value, timeouts=timeouts, waitErrors=wait_errors,
                        statusErrors=status_errors, inconsistentSignaled=inconsistent, noticeError=notice_error)
        if not observed:
            failure = str(c.get_last_error())
            status_errors[failure] = status_errors.get(failure, 0) + 1
        if state == 0:
            inconsistent += 1
        cycles += 1
        if notice_error is None and (cycles == 1 or cycles % 12 == 0):
            try:
                notice(dict(stage="brokerTerminalStatePending", waits=cycles, timeouts=timeouts,
                            waitErrors=wait_errors.copy(), statusErrors=status_errors.copy(),
                            inconsistentSignaled=inconsistent, custodyRetained=True))
            except OSError as error:
                notice_error = dict(type=type(error).__name__, errno=error.errno,
                                    winerror=getattr(error, "winerror", None))
        if state != 258:
            # WAIT_FAILED and an inconsistent signaled state can return immediately.
            pause(5)


def run_live(custody, manifest, installed_access, attestation, launch_python,
             scope, pe, direct, api, template, new_event, signal, close, wait, wait_any, get_exit,
             state, test_rights, shell, bind, broker, names, profiles, nonce, owner, role, spare, session, journal=None):
    must = api["must"]
    ready, done, broker_process = None, None, None
    records, checks, child_rounds = [], {}, []
    creation_refusal = None
    broker_observation = None
    journal_result = None
    signal_failed = False
    signal_error = None
    try:
        ready, done = new_event("ready"), new_event("done")
        print("COLLAUDO_STAZIONE_CONSENSO_WINDOWS", flush=True)
        broker_process = trigger(shell, bind, broker, nonce, owner, role, spare, session)
        waited = wait_any(2, (w.HANDLE * 2)(ready, broker_process), False, 15000)
        if waited != 0:
            code = w.DWORD()
            must(get_exit(broker_process, c.byref(code)))
            raise RuntimeError(f"No broker ready signal, wait={waited}, brokerExit={code.value}")
        descriptors = {key: state(name, True) for key, name in names.items()}
        with pe["scratch_directory"](Path(tempfile.gettempdir()).resolve(strict=True)) as work:
            api["protect"](work, owner, role, spare, (0x1200A9, 0x1200A9))
            runtime = shutil.copytree(PYTHON.parent, work / "python")
            impl = scope["impl"]
            impl["verify_runtime"](runtime, manifest)
            api["protect"](runtime, owner, role, spare, (0x1200A9, 0x1200A9))
            for _, path in impl["enumerate_runtime"](runtime):
                api["protect"](path, owner, role, spare, (0x1200A9, 0x1200A9))
            witnesses = {}
            for index, name in enumerate(("win32u.dll", "gdi32.dll", "user32.dll", "ole32.dll")):
                path = work / f"load-{index}.exe"
                raw = direct["witness"](template, name, 0x800)
                with path.open("xb") as writer:
                    writer.write(raw)
                api["protect"](path, owner, role, spare, (0x1200A9, 0x1200A9))
                witnesses[name] = (path, raw)
            for profile, sids in profiles:
                with scope["restricted"](sids) as token:
                    checks[profile] = {label: test_rights(sd, token) for label, sd in descriptors.items()}
                    for label, station in names.items():
                        try:
                            identity = attestation["attest"](launch_python, scope, token, sids, runtime/"python.exe",
                                                             work, work/f"{profile}-{label}-identity",
                                                             session, station, "Fixture",
                                                             allow_preinterpreter_denial=profile == "restricted" and label == "roleAbsent")
                        except attestation["SynchronousCreationRefusal"] as refusal:
                            raise MatrixCreationRefusal(profile, label, refusal.winerror) from refusal
                        if profile == "control" and (not identity["userObjectsVerified"]
                                or identity["nativeLibraries"] != {"gdi32.dll":0, "ole32.dll":0}):
                            raise RuntimeError(f"Child control did not attest station and native libraries: {label}")
                        child_rounds.append(dict(profile=profile, station=label, proof=identity))
                        for name, (path, _raw) in witnesses.items():
                            outcome = scope["process_case"](token, sids, path, [], work, station + "\\Fixture")
                            code = outcome.get("exitCode")
                            if not outcome.get("restrictedListVerified") or code is None:
                                raise RuntimeError(f"No verified exit: {label}/{profile}/{name}: {outcome}")
                            if profile == "control" and code != 37:
                                raise RuntimeError(f"Positive control failed: {label}/{name} {outcome}")
                            records.append(dict(profile=profile, station=label, target=name, exitCode=code))
                    if journal is not None and profile == "restricted":
                        journal_result = journal["prove"](attestation, launch_python, scope, token, sids,
                                                          runtime, work, api, owner, role, spare,
                                                          session, names["roleGranted"], nonce)
            for path, raw in witnesses.values():
                if path.read_bytes() != raw:
                    raise ValueError("Test image changed")
            impl["verify_runtime"](runtime, manifest)
        if any(checks["restricted"]["roleAbsent"].values()) or not all(checks["restricted"]["roleGranted"].values()):
            raise ValueError("The station ACLs did not discriminate the restricted role")
    except MatrixCreationRefusal as error:
        creation_refusal = error.evidence
    finally:
        try:
            if done:
                c.set_last_error(0)
                signal_failed = not signal(done)
                if signal_failed:
                    signal_error = c.get_last_error()
            if broker_process:
                broker_observation = wait_for_broker(
                    broker_process, wait, get_exit, sleep,
                    lambda entry: print(json.dumps(entry, sort_keys=True), flush=True))
        finally:
            for handle in (broker_process, done, ready):
                if handle:
                    must(close(handle))
    if broker_observation is None or broker_observation["exitCode"] != 0 or not all(state(name, False) is None for name in names.values()):
        raise RuntimeError("Broker exit or station retirement is unverified")
    qualified = next((x["proof"] for x in child_rounds if x["profile"] == "restricted" and x["station"] == "roleGranted"), None)
    return dict(schema="BKL046_R18_PRIVATE_STATION_RETAINED_RUNTIME_V6_R4", protocolSha256=AUTHORITY,
                access=checks, installedDirectoryAccess=installed_access, records=records, childAttestation=child_rounds,
                synchronousCreationRefusal=creation_refusal, brokerTerminal=broker_observation,
                brokerSignalFailed=signal_failed, brokerSignalWinError=signal_error,
                restrictedSameChildStationAndLibrariesPassed=not signal_failed and creation_refusal is None and qualified is not None and qualified["userObjectsVerified"]
                    and qualified["nativeLibraries"] == {"gdi32.dll":0, "ole32.dll":0},
                journalWitness=journal_result, fixtureStationsRetired=len(names), nativeExecutions=0, productionQualified=False, signatures=0)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--preflight" and len(args) in (1, 2):
        main(Path(args[1]) if len(args) == 2 else None, True)
    elif len(args) == 1:
        main(Path(args[0]), False)
    else:
        raise SystemExit("Pass --preflight [new report] or the path to a new live report")
