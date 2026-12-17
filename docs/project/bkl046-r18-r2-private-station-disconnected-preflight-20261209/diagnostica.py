"""Run ordinary test witnesses while a one-shot broker holds private stations."""
import base64
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile


ROOT = Path(__file__).parent
O = Path("O:/")
PAIR = O / "BKL046-R18-R2-Diagnosi-Permessi-Desktop-20261209/diagnostica.py"
DIRECT = O / "BKL046-R18-R2-Diagnosi-LoadLibrary-20261209/diagnostica.py"
MINIMAL = O / "BKL046-R18-R2-Diagnosi-Eseguibile-Minimo-v2-20261209/diagnostica.py"
PYTHON = Path(r"C:\Program Files\DSG-MARS-v12-Signer\python\python.exe")
AUTHORITY = "badf952ffe587b26239b389fcdefcbbfe1e89db4bf98ef2a2eca217f8dc6a530"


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
        station = open_station(name, False, 0x20000)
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
    names = {label: "DSGFixture" + nonce + suffix for label, suffix in (("roleAbsent","A"), ("roleGranted","B"))}
    profiles = (("control", set()), ("restricted", {role, "S-1-1-0", "S-1-5-32-545"}))
    if role == spare or not all(state(name, False) is None for name in names.values()):
        raise ValueError("Fixture identities collide")
    for profile, sids in profiles:
        with scope["restricted"](sids) as token:
            scope["assert_lists"](token, sids)
    if preflight:
        print(json.dumps(dict(preflight=True, session=session_id.value, connectionState=connection_state,
                              elevationPromptAvailable=connection_state == 0, stationCreated=False)))
        return

    if connection_state != 0:
        raise RuntimeError(f"Interactive Windows session is disconnected or inactive: {connection_state}")

    def new_event(label):
        handle = must(event(None, True, False, f"Local\\DSG-R18-{label}-{nonce}"))
        if c.get_last_error() == 183:
            must(close(handle))
            raise ValueError("Temporary event already exists")
        return handle

    ready, done, broker_process = None, None, None
    records, checks = [], {}
    try:
        ready, done = new_event("ready"), new_event("done")
        print("COLLAUDO_STAZIONE_CONSENSO_WINDOWS", flush=True)
        broker_process = trigger(shell, bind, broker, nonce, owner, role, spare, session_id.value)
        waited = wait_any(2, (w.HANDLE * 2)(ready, broker_process), False, 15000)
        if waited != 0:
            code = w.DWORD()
            must(get_exit(broker_process, c.byref(code)))
            raise RuntimeError(f"No broker ready signal, wait={waited}, brokerExit={code.value}")
        descriptors = {key: state(name, True) for key, name in names.items()}
        template = pe["witness"]("kernel32.dll", "ExitProcess")
        with pe["scratch_directory"](Path(tempfile.gettempdir()).resolve(strict=True)) as work:
            api["protect"](work, owner, role, spare, (0x1200A9, 0x1200A9))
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
                        for name, (path, _raw) in witnesses.items():
                            outcome = scope["process_case"](token, sids, path, [], work, station + "\\Fixture")
                            code = outcome.get("exitCode")
                            if not outcome.get("restrictedListVerified") or code is None:
                                raise RuntimeError(f"No verified exit: {label}/{profile}/{name}: {outcome}")
                            if profile == "control" and code != 37:
                                raise RuntimeError(f"Positive control failed: {label}/{name} {outcome}")
                            records.append(dict(profile=profile, station=label, target=name, exitCode=code))
            for path, raw in witnesses.values():
                if path.read_bytes() != raw:
                    raise ValueError("Test image changed")
        if any(checks["restricted"]["roleAbsent"].values()) or not all(checks["restricted"]["roleGranted"].values()):
            raise ValueError("The station ACLs did not discriminate the restricted role")
    finally:
        try:
            if done:
                must(signal(done))
            if broker_process:
                if wait(broker_process, 50000) != 0:
                    raise RuntimeError("Elevated broker process did not exit after done")
                broker_exit = w.DWORD()
                must(get_exit(broker_process, c.byref(broker_exit)))
        finally:
            for handle in (broker_process, done, ready):
                if handle:
                    must(close(handle))
    if broker_exit.value != 0 or not all(state(name, False) is None for name in names.values()):
        raise RuntimeError("Broker exit or station retirement is unverified")
    result = dict(schema=plan["schema"], protocolSha256=AUTHORITY, access=checks, records=records,
                  fixtureStationsRetired=len(names), nativeExecutions=0, productionQualified=False, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2)
        writer.write("\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass --preflight or the path to a new report")
    main(Path(sys.argv[1]), sys.argv[1] == "--preflight")
