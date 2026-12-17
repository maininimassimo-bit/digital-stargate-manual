"""Observe startup of a detached Python fixture with explicitly scoped standard handles."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def run_python(scope, token, names, exe, expression, work, case_dir):
    api, bind = scope["api"], scope["bind"]
    must, kernel, start_type, proc_type = api["must"], api["K"], scope["STARTUP"], scope["PROC"]

    class ExtendedStartup(ct.Structure):
        _fields_ = [("base", start_type), ("attributes", ct.c_void_p)]

    initialize = bind(kernel, "InitializeProcThreadAttributeList", w.BOOL, ct.c_void_p, w.DWORD, w.DWORD, ct.POINTER(ct.c_size_t))
    update = bind(kernel, "UpdateProcThreadAttribute", w.BOOL, ct.c_void_p, w.DWORD, ct.c_size_t, ct.c_void_p,
                  ct.c_size_t, ct.c_void_p, ct.c_void_p)
    delete = bind(kernel, "DeleteProcThreadAttributeList", None, ct.c_void_p)
    create = bind(api["A"], "CreateProcessAsUserW", w.BOOL, w.HANDLE, w.LPCWSTR, w.LPWSTR, ct.c_void_p, ct.c_void_p,
                  w.BOOL, w.DWORD, ct.c_void_p, w.LPCWSTR, ct.POINTER(ExtendedStartup), ct.POINTER(proc_type))
    wait = bind(kernel, "WaitForSingleObject", w.DWORD, w.HANDLE, w.DWORD)
    resume = bind(kernel, "ResumeThread", w.DWORD, w.HANDLE)
    get_exit = bind(kernel, "GetExitCodeProcess", w.BOOL, w.HANDLE, ct.POINTER(w.DWORD))
    terminate = bind(kernel, "TerminateProcess", w.BOOL, w.HANDLE, w.DWORD)
    case_dir.mkdir()
    stdin, stdout, stderr = (case_dir / leaf for leaf in ("in.txt", "out.txt", "err.txt"))
    stdin.touch(exist_ok=False)
    required = ct.c_size_t()
    if initialize(None, 1, 0, ct.byref(required)) or ct.get_last_error() != 122 or not required.value:
        raise RuntimeError("Could not size the handle-list attribute")
    attributes = ct.create_string_buffer(required.value)
    must(initialize(attributes, 1, 0, ct.byref(required)))
    process = proc_type()
    try:
        with stdin.open("rb") as stream_in, stdout.open("xb") as stream_out, stderr.open("xb") as stream_err:
            handles = [msvcrt.get_osfhandle(stream.fileno()) for stream in (stream_in, stream_out, stream_err)]
            vector = (w.HANDLE * len(handles))(*handles)
            start = ExtendedStartup()
            start.base.cb = ct.sizeof(start)
            start.base.flags = 0x100
            start.base.stdin, start.base.stdout, start.base.stderr = handles
            start.attributes = ct.cast(attributes, ct.c_void_p)
            try:
                marked = []
                try:
                    for handle in handles:
                        os.set_handle_inheritable(handle, True)
                        marked.append(handle)
                    must(update(attributes, 0, 0x00020002, ct.byref(vector), ct.sizeof(vector), None, None))
                    cmd = ct.create_unicode_buffer(subprocess.list2cmdline([str(exe), "-I", "-S", "-B", "-c", expression]))
                    flags = 0x00080000 | 8 | 4
                    must(create(token, str(exe), cmd, None, None, True, flags, None, str(work), ct.byref(start), ct.byref(process)))
                finally:
                    reset_error = None
                    for handle in marked:
                        try:
                            os.set_handle_inheritable(handle, False)
                        except OSError as error:
                            reset_error = error
                    if reset_error is not None:
                        raise reset_error
                observed = w.HANDLE()
                must(api["open_process_token"](process.process, 8, ct.byref(observed)))
                try:
                    scope["assert_lists"](observed, names)
                finally:
                    must(api["close"](observed))
                if resume(process.thread) != 1:
                    raise RuntimeError("Unexpected suspend count")
                if wait(process.process, 12000) != 0:
                    raise RuntimeError("Detached Python did not exit")
                result = w.DWORD()
                must(get_exit(process.process, ct.byref(result)))
            finally:
                if process.process:
                    try:
                        if wait(process.process, 0) == 258:
                            must(terminate(process.process, 125))
                            if wait(process.process, 5000) != 0:
                                raise RuntimeError("Fixture process not reaped")
                    finally:
                        must(api["close"](process.thread))
                        must(api["close"](process.process))
    finally:
        delete(attributes)

    out = stdout.read_bytes()
    err = stderr.read_bytes()
    if len(out) > 1024 or len(err) > 8192:
        raise ValueError("Unexpected fixture report size")
    diagnostic = err.decode("utf-8", "replace").replace(str(work), "<fixture>")
    allowed_lines = [line.strip() for line in diagnostic.splitlines()
                     if line.lstrip().startswith(("Fatal Python error:", "OSError:", "PermissionError:",
                                                  "ImportError:", "ModuleNotFoundError:", "RuntimeError:"))]
    return dict(exitCode=int(result.value), marker=out.strip().decode("ascii", "replace"),
                stderrRelevant=allowed_lines, stderrBytes=len(err), inheritedHandleCount=3, restrictedListVerified=True)


def main(output):
    root = Path(__file__).parent
    authority = "fc6164e07305c9de36c7c77818c9056bb7bf156ca2d0b84a49926186685dfffc"
    plan = json.loads(pinned(root / "stdio-protocol.json", authority))
    first = json.loads(pinned(root / "runtime-riscontro.json", plan["runtimeReceipt"]))
    if first["records"][1]["cases"]["privatePython"]["exitCode"] != 1:
        raise ValueError("Expected unbound detached baseline differs")
    baseline = Path("O:/BKL046-R18-R2-Diagnosi-Loader-Ristretto-20261209/diagnostica.py")
    source, ending = pinned(baseline, plan["loaderSource"]).decode().rsplit("\nmain(Path(sys.argv[1]))", 1)
    if ending.strip():
        raise ValueError("Frozen instrumentation boundary differs")
    scope = dict(__file__=str(baseline), __name__="detached_stdio_probe")
    exec(compile(source, str(baseline), "exec"), scope)
    api, impl = scope["api"], scope["impl"]
    manifest = json.loads(scope["verified"](impl["PREVIOUS"] / "runtime.json", impl["PLAN"]["runtimeInventorySha256"]))
    owner = api["owner_sid"]()
    role, spare = ("S-1-5-21-18533652-32417123-44882915-" + str(10000 + secrets.randbelow(1000000000))
                   for _ in range(2))
    if role == spare:
        raise ValueError("Fixture SID collision")
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    records = []
    with tempfile.TemporaryDirectory(prefix="bkl046-detached-stdio-", dir=parent) as tmp:
        work = Path(tmp).resolve(strict=True)
        if work.parent != parent or not work.name.startswith("bkl046-detached-stdio-"):
            raise ValueError("Temporary output root differs")
        runtime = shutil.copytree(impl["INSTALLED"], work / "python")
        impl["verify_runtime"](runtime, manifest)
        for directory in (work, runtime):
            api["protect"](directory, owner, role, spare, (0x1200A9, 0x1200A9))
        for _, path in impl["enumerate_runtime"](runtime):
            api["protect"](path, owner, role, spare, (0x1200A9, 0x1200A9))
        for profile, names in (("control", set()), ("restricted", {role, "S-1-1-0", "S-1-5-32-545"})):
            with scope["restricted"](names) as token:
                for name, imports in (("interpreter", ""), ("json", "import json; "), ("ctypes", "import json,ctypes; ")):
                    command = imports + "print('BKL046_FIXTURE_OK',flush=True); raise SystemExit(37)"
                    record = run_python(scope, token, names, runtime / "python.exe", command, work, work / f"{profile}-{name}")
                    records.append(dict(profile=profile, phase=name, **record))
        impl["verify_runtime"](runtime, manifest)
    result = dict(schema=plan["schema"], protocolSha256=authority, cases=records,
                  productionQualified=False, nativeExecutions=0, signatures=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result, writer, sort_keys=True, indent=2, allow_nan=False)
        writer.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
