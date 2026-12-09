"""Check separate native Python imports and observe own child DLL mappings."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import sys
import tempfile
from time import monotonic


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("Frozen instrumentation boundary differs")
    return source.replace(old, new)


def trace_child(scope, process, runtime, event_type):
    api = scope["api"]
    bind, must, kernel = scope["bind"], api["must"], api["K"]
    resume = bind(kernel, "ResumeThread", w.DWORD, w.HANDLE)
    wait = bind(kernel, "WaitForDebugEvent", w.BOOL, ct.POINTER(event_type), w.DWORD)
    cont = bind(kernel, "ContinueDebugEvent", w.BOOL, w.DWORD, w.DWORD, w.DWORD)
    termination = bind(kernel, "WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD)
    kill = bind(kernel, "TerminateProcess", w.BOOL, w.HANDLE, w.DWORD)
    image_path = bind(kernel, "GetFinalPathNameByHandleW", w.DWORD, w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD)
    valid = ct.c_void_p(-1).value

    def add_module(handle):
        if not handle or handle == valid:
            modules.add(("unavailable", ""))
            return
        try:
            path = ct.create_unicode_buffer(32768)
            length = image_path(handle, path, len(path), 0)
            if not 0 < length < len(path):
                modules.add(("unavailable", ""))
                return
            spelling = Path(path.value.removeprefix("\\\\?\\"))
            parent = str(spelling.parent).casefold()
            base = str(runtime).casefold()
            if parent == base or parent.startswith(base + "\\"):
                kind = "privateRuntime"
            elif parent == str(Path(os.environ["SystemRoot"]) / "System32").casefold():
                kind = "system32"
            else:
                kind = "other"
            modules.add((kind, spelling.name.lower()))
        finally:
            must(api["close"](handle))

    modules, exceptions = set(), []
    initial_breakpoint_seen = False
    process_exited = False
    try:
        if resume(process.thread) != 1:
            raise OSError("Unexpected suspend count")
        deadline = monotonic() + 15
        while monotonic() < deadline:
            event = event_type()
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
                    add_module(event.payload.created.file)
                elif event.kind == 6:
                    add_module(event.payload.dll.file)
                elif event.kind == 1:
                    code = int(event.payload.exception.record.code)
                    is_first = bool(event.payload.exception.firstChance)
                    exceptions.append((f"0x{code:08X}", is_first))
                    if is_first and code == 0x80000003 and not initial_breakpoint_seen:
                        initial_breakpoint_seen = True
                    else:
                        disposition = 0x80010001
                elif event.kind == 5:
                    code = int(event.payload.exitCode)
                    process_exited = True
            finally:
                must(cont(event.pid, event.tid, disposition))
            if process_exited:
                if termination(process.process, 5000) != 0:
                    raise RuntimeError("Fixture exit not signaled")
                return dict(exitCode=code, modules=[dict(scope=s, name=n) for s,n in sorted(modules)],
                            initialBreakpoint=initial_breakpoint_seen, exceptions=exceptions)
        raise TimeoutError("Fixture debug deadline expired")
    finally:
        if not process_exited and termination(process.process, 0) == 258:
            must(kill(process.process, 125))
            end = monotonic() + 5
            while monotonic() < end and termination(process.process, 0) == 258:
                event = event_type()
                if wait(ct.byref(event), 250):
                    try:
                        if event.kind == 3:
                            add_module(event.payload.created.file)
                        elif event.kind == 6:
                            add_module(event.payload.dll.file)
                    finally:
                        must(cont(event.pid, event.tid, 0x00010002))
            if termination(process.process, 0) == 258:
                raise RuntimeError("Fixture process not reaped")


def main(output):
    root = Path(__file__).parent
    authority = "4935511d12275b6e3d143c27607bc99060cf3f83888f8d17764339510d351d35"
    plan = json.loads(pinned(root / "protocollo.json", authority))
    previous = Path("O:/BKL046-R18-R2-Diagnosi-Sottosistema-Windows-20261209")
    prior = json.loads(pinned(previous / "stdio-riscontro.json", plan["stdioReceipt"]))
    ctypes = next(row for row in prior["cases"] if row["profile"] == "restricted" and row["phase"] == "ctypes")
    if ctypes["exitCode"] != 1 or not any("_ctypes" in s for s in ctypes["stderrRelevant"]):
        raise ValueError("Frozen import failure differs")
    debugger = Path("O:/BKL046-R18-R2-Traccia-Eventi-Loader-20261209/diagnostica.py")
    events = dict(__file__=str(debugger), __name__="event_layout")
    exec(compile(pinned(debugger, plan["debugEngine"]), str(debugger), "exec"), events)
    event_type = events["DebugEvent"]
    if ct.sizeof(event_type) != 176 or event_type.payload.offset != 16:
        raise ValueError("Unexpected debug event ABI")
    baseline = Path("O:/BKL046-R18-R2-Diagnosi-Loader-Ristretto-20261209/diagnostica.py")
    source, ending = pinned(baseline, plan["loaderSource"]).decode().rsplit("\nmain(Path(sys.argv[1]))", 1)
    if ending.strip():
        raise ValueError("Frozen launch boundary differs")
    scope = dict(__file__=str(baseline), __name__="native_import_probe")
    exec(compile(source, str(baseline), "exec"), scope)

    plan_stdio = previous / "stdio.py"
    source = pinned(plan_stdio, plan["stdioSource"]).decode().split("\ndef main(output):", 1)[0]
    source = once(source, "def run_python(scope, token, names, exe, expression, work, case_dir):",
                  "def run_python(scope, token, names, exe, expression, work, case_dir, debug=False):")
    source = once(source, "    process = proc_type()", "    process = proc_type()\n    debug_trace = None")
    source = once(source, "                    flags = 0x00080000 | 8 | 4", "                    flags = 0x00080000 | 8 | 4 | (2 if debug else 0)")
    source = once(source, '''                if resume(process.thread) != 1:
                    raise RuntimeError("Unexpected suspend count")
                if wait(process.process, 12000) != 0:
                    raise RuntimeError("Detached Python did not exit")
                result = w.DWORD()
                must(get_exit(process.process, ct.byref(result)))''',
                  '''                result = w.DWORD()
                if debug:
                    debug_trace = trace_child(scope, process, exe.parent, event_type)
                    result.value = debug_trace["exitCode"]
                else:
                    if resume(process.thread) != 1:
                        raise RuntimeError("Unexpected suspend count")
                    if wait(process.process, 12000) != 0:
                        raise RuntimeError("Detached Python did not exit")
                    must(get_exit(process.process, ct.byref(result)))''')
    source = once(source, "stderrRelevant=allowed_lines, stderrBytes=len(err), inheritedHandleCount=3, restrictedListVerified=True)",
                  "stderrRelevant=allowed_lines, stderrBytes=len(err), inheritedHandleCount=3, restrictedListVerified=True, debugTrace=debug_trace)")
    stdio = dict(__file__=str(plan_stdio), __name__="instrumented_fixture_stdio", trace_child=trace_child, event_type=event_type)
    exec(compile(source, str(plan_stdio), "exec"), stdio)

    api, impl = scope["api"], scope["impl"]
    manifest = json.loads(scope["verified"](impl["PREVIOUS"] / "runtime.json", impl["PLAN"]["runtimeInventorySha256"]))
    owner = api["owner_sid"]()
    role, spare = ("S-1-5-21-18533652-32417123-44882915-" + str(10000 + secrets.randbelow(1000000000))
                   for _ in range(2))
    if role == spare:
        raise ValueError("Fixture SID collision")
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    records = []
    with tempfile.TemporaryDirectory(prefix="bkl046-native-import-", dir=parent) as tmp:
        work = Path(tmp).resolve(strict=True)
        if work.parent != parent or not work.name.startswith("bkl046-native-import-"):
            raise ValueError("Temporary output root differs")
        runtime = shutil.copytree(impl["INSTALLED"], work / "python")
        impl["verify_runtime"](runtime, manifest)
        for directory in (work, runtime):
            api["protect"](directory, owner, role, spare, (0x1200A9, 0x1200A9))
        for _, path in impl["enumerate_runtime"](runtime):
            api["protect"](path, owner, role, spare, (0x1200A9, 0x1200A9))
        for profile, names in (("control", set()), ("restricted", {role, "S-1-1-0", "S-1-5-32-545"})):
            with scope["restricted"](names) as token:
                for module in plan["modules"]:
                    if not module.isidentifier():
                        raise ValueError("Invalid fixture module")
                    command = f"import {module}; print('BKL046_FIXTURE_OK',flush=True); raise SystemExit(37)"
                    plain = stdio["run_python"](scope, token, names, runtime / "python.exe", command, work,
                                                work / f"{profile}-{module}-plain")
                    trace = None
                    if module in plan["tracedModules"]:
                        trace = stdio["run_python"](scope, token, names, runtime / "python.exe", command, work,
                                                     work / f"{profile}-{module}-trace", debug=True)
                        if (trace["exitCode"], trace["marker"]) != (plain["exitCode"], plain["marker"]):
                            raise ValueError("Debugger changed fixture exit or marker")
                    if profile == "control" and plain["exitCode"] != 37:
                        raise ValueError("Control fixture could not import")
                    records.append(dict(profile=profile, module=module, plain=plain, trace=trace))
        impl["verify_runtime"](runtime, manifest)
    result = dict(schema=plan["schema"], protocolSha256=authority, cases=records,
                  productionQualified=False, nativeExecutions=0, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
