"""Observe restricted test-child startup through Windows user-mode debug events."""
import ctypes as ct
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
from time import monotonic


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


class ExceptionRecord(ct.Structure):
    _fields_ = [("code", w.DWORD), ("flags", w.DWORD), ("record", ct.c_void_p),
                ("address", ct.c_void_p), ("count", w.DWORD), ("parameters", ct.c_size_t * 15)]


class ExceptionInfo(ct.Structure):
    _fields_ = [("record", ExceptionRecord), ("firstChance", w.DWORD)]


class CreateInfo(ct.Structure):
    _fields_ = [("file", w.HANDLE), ("process", w.HANDLE), ("thread", w.HANDLE), ("base", ct.c_void_p),
                ("offset", w.DWORD), ("size", w.DWORD), ("tls", ct.c_void_p),
                ("start", ct.c_void_p), ("namePtr", ct.c_void_p), ("unicode", w.WORD)]


class DllInfo(ct.Structure):
    _fields_ = [("file", w.HANDLE), ("base", ct.c_void_p), ("offset", w.DWORD),
                ("size", w.DWORD), ("namePtr", ct.c_void_p), ("unicode", w.WORD)]


class EventPayload(ct.Union):
    _fields_ = [("exception", ExceptionInfo), ("created", CreateInfo),
                ("dll", DllInfo), ("exitCode", w.DWORD)]


class DebugEvent(ct.Structure):
    _fields_ = [("kind", w.DWORD), ("pid", w.DWORD), ("tid", w.DWORD), ("payload", EventPayload)]


def debug_case(scope, token, names, exe, args, work, runtime):
    api = scope["api"]
    bind, must, kernel = scope["bind"], api["must"], api["K"]
    start, process = scope["STARTUP"](), scope["PROC"]()
    start.cb = ct.sizeof(start)
    create = bind(api["A"], "CreateProcessAsUserW", w.BOOL, w.HANDLE, w.LPCWSTR, w.LPWSTR, ct.c_void_p,
                  ct.c_void_p, w.BOOL, w.DWORD, ct.c_void_p, w.LPCWSTR,
                  ct.POINTER(scope["STARTUP"]), ct.POINTER(scope["PROC"]))
    resume = bind(kernel, "ResumeThread", w.DWORD, w.HANDLE)
    wait = bind(kernel, "WaitForDebugEvent", w.BOOL, ct.POINTER(DebugEvent), w.DWORD)
    cont = bind(kernel, "ContinueDebugEvent", w.BOOL, w.DWORD, w.DWORD, w.DWORD)
    terminate = bind(kernel, "TerminateProcess", w.BOOL, w.HANDLE, w.DWORD)
    signaled = bind(kernel, "WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD)
    image_path = bind(kernel, "GetFinalPathNameByHandleW", w.DWORD, w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD)
    valid = ct.c_void_p(-1).value

    def module_name(handle):
        if not handle or handle == valid:
            return dict(name=None, scope="unavailable")
        try:
            path = ct.create_unicode_buffer(32768)
            length = image_path(handle, path, len(path), 0)
            if not 0 < length < len(path):
                return dict(name=None, scope="unavailable")
            spelling = path.value.removeprefix("\\\\?\\")
            parent = str(Path(spelling).parent).casefold()
            base = str(runtime).casefold()
            if parent == base or parent.startswith(base + "\\"):
                kind = "privateRuntime"
            elif parent == str(Path(os.environ["SystemRoot"]) / "System32").casefold():
                kind = "system32"
            else:
                kind = "other"
            return dict(name=Path(spelling).name.lower(), scope=kind)
        finally:
            must(api["close"](handle))

    command = ct.create_unicode_buffer(subprocess.list2cmdline([str(exe), *args]))
    flags = 0x08000000 | 0x00000004 | 0x00000002
    if not create(token, str(exe), command, None, None, False, flags, None, str(work), ct.byref(start), ct.byref(process)):
        return dict(created=False, win32=ct.get_last_error(), events=[])
    events = []
    initial_breakpoint_seen = False
    process_exited = False
    try:
        actual = w.HANDLE()
        must(api["open_process_token"](process.process, 8, ct.byref(actual)))
        try:
            scope["assert_lists"](actual, names)
        finally:
            must(api["close"](actual))
        if resume(process.thread) != 1:
            raise OSError("Unexpected suspend count")
        deadline = monotonic() + 15
        while monotonic() < deadline:
            event = DebugEvent()
            if not wait(ct.byref(event), 250):
                error = ct.get_last_error()
                if error in (121, 258):
                    continue
                raise ct.WinError(error)
            disposition = 0x00010002
            try:
                if event.pid != process.pid:
                    raise RuntimeError("Unexpected debug target PID")
                if event.kind == 3:
                    events.append(dict(kind="create", **module_name(event.payload.created.file)))
                elif event.kind == 6:
                    events.append(dict(kind="load", **module_name(event.payload.dll.file)))
                elif event.kind == 1:
                    code = int(event.payload.exception.record.code)
                    first = bool(event.payload.exception.firstChance)
                    events.append(dict(kind="exception", code=f"0x{code:08X}", firstChance=first))
                    if first and code == 0x80000003 and not initial_breakpoint_seen:
                        initial_breakpoint_seen = True
                    else:
                        disposition = 0x80010001
                elif event.kind == 5:
                    code = int(event.payload.exitCode)
                    events.append(dict(kind="exit", code=f"0x{code:08X}"))
                    process_exited = True
            finally:
                must(cont(event.pid, event.tid, disposition))
            if process_exited:
                return dict(created=True, exitCode=code, events=events)
        raise TimeoutError("Fixture debug deadline expired")
    finally:
        try:
            if not process_exited and signaled(process.process, 0) == 258:
                must(terminate(process.process, 125))
                end = monotonic() + 5
                while monotonic() < end and signaled(process.process, 0) == 258:
                    event = DebugEvent()
                    if wait(ct.byref(event), 250):
                        try:
                            if event.kind == 3:
                                module_name(event.payload.created.file)
                            elif event.kind == 6:
                                module_name(event.payload.dll.file)
                        finally:
                            must(cont(event.pid, event.tid, 0x00010002))
                if signaled(process.process, 0) == 258:
                    raise RuntimeError("Fixture process not reaped")
        finally:
            must(api["close"](process.thread))
            must(api["close"](process.process))


def main(output):
    root = Path(__file__).parent
    authority = "1cfd2a0f4a7c769117ffbf9aac19985e704b207159c18ad835b1ffd73b76103f"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    loader = Path("O:/BKL046-R18-R2-Diagnosi-Loader-Ristretto-20261209")
    prior = json.loads(pinned(loader / "riscontro.json", plan["loaderReceipt"]))
    if sum(case["status"]["exitCode"] == 0xC0000142 for case in prior["cases"]) != 8:
        raise ValueError("Frozen failing baseline differs")
    path = loader / "diagnostica.py"
    source, ending = pinned(path, plan["loaderSource"]).decode().rsplit("\nmain(Path(sys.argv[1]))", 1)
    if ending.strip() or ct.sizeof(DebugEvent) != 176 or DebugEvent.payload.offset != 16:
        raise ValueError("Unexpected launcher or debug event ABI")
    scope = dict(__file__=str(path), __name__="debug_launch_probe")
    exec(compile(source, str(path), "exec"), scope)
    api, impl = scope["api"], scope["impl"]
    manifest = json.loads(scope["verified"](impl["PREVIOUS"] / "runtime.json", impl["PLAN"]["runtimeInventorySha256"]))
    owner = api["owner_sid"]()
    role, spare = ("S-1-5-21-18533652-32417123-44882915-" + str(10000 + secrets.randbelow(1000000000))
                   for _ in range(2))
    if role == spare:
        raise ValueError("Duplicate fixture SIDs")
    modes = (("control", set()), ("restricted", {role, "S-1-1-0", "S-1-5-32-545"}))
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    records = []
    with tempfile.TemporaryDirectory(prefix="bkl046-child-events-", dir=parent) as tmp:
        work = Path(tmp).resolve(strict=True)
        if work.parent != parent or not work.name.startswith("bkl046-child-events-"):
            raise ValueError("Temporary output root differs")
        runtime = shutil.copytree(impl["INSTALLED"], work / "python")
        impl["verify_runtime"](runtime, manifest)
        for directory in (work, runtime):
            api["protect"](directory, owner, role, spare, (0x1200A9, 0x1200A9))
        for _, path in impl["enumerate_runtime"](runtime):
            api["protect"](path, owner, role, spare, (0x1200A9, 0x1200A9))
        commands = {
            "systemCmd": (Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe", ["/d", "/c", "exit", "37"]),
            "privatePython": (runtime / "python.exe", ["-I", "-S", "-B", "-c", "import json,ctypes; raise SystemExit(37)"]),
        }
        for label, names in modes:
            with scope["restricted"](names) as token:
                for image, (exe, args) in commands.items():
                    plain = scope["process_case"](token, names, exe, args, work, None)
                    observed = debug_case(scope, token, names, exe, args, work, runtime)
                    records.append(dict(profile=label, image=image, plain=plain, debug=observed))
        impl["verify_runtime"](runtime, manifest)
    result = dict(schema=plan["schema"], protocolSha256=authority, cases=records,
                  productionQualified=False, nativeExecutions=0, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
