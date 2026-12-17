from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("permit_ntfs", ROOT / "pubblica.py")
permit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(permit)

PROBE = """
import ctypes as c
from ctypes import wintypes as w
import json, sys
from pathlib import Path
path = Path(sys.argv[1])
kernel = c.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
kernel.CreateFileW.restype = w.HANDLE
kernel.CloseHandle.argtypes = [w.HANDLE]
kernel.CloseHandle.restype = w.BOOL
def open_read():
    handle = kernel.CreateFileW(str(path), 0x80000000, 7, None, 3, 0x80, None)
    if handle == c.c_void_p(-1).value:
        raise c.WinError(c.get_last_error())
    assert kernel.CloseHandle(handle)
actions = {"read": open_read,
           "rename": lambda: path.rename(path.with_suffix(".external"))}
result = {}
for name in sys.argv[2:]:
    try:
        actions[name]()
    except OSError as exc:
        result[name] = exc.winerror
    else:
        result[name] = 0
print(json.dumps(result))
"""


def probe(path, *operations):
    reply = subprocess.check_output([sys.executable, "-I", "-S", "-B", "-c", PROBE, str(path), *operations],
                                    timeout=5)
    return json.loads(reply)


def run(operation, mode):
    operation.mkdir()
    target = operation / permit.FINAL
    checks = 0
    stage_probe = None
    final_probe = None
    published = None
    fault = None
    token = secrets.token_bytes(32)
    original_rename = permit.rename_without_replace

    def verify():
        nonlocal checks, stage_probe
        checks += 1
        if checks == 1:
            return True
        stages = list(operation.glob("*.pending"))
        assert checks == 2 and len(stages) == 1 and not target.exists()
        stage_probe = probe(stages[0], "read", "rename")
        assert stage_probe == {"read": 32, "rename": 32}, stage_probe
        if mode == "collision":
            with target.open("xb") as file:
                file.write(b"unchanged fixture occupant")
        return mode != "permissionLost"

    def rename_then_observe(files, handle, destination):
        nonlocal final_probe
        result = original_rename(files, handle, destination)
        assert not list(operation.glob("*.pending"))
        final_probe = probe(destination, "read")
        assert final_probe == {"read": 32}, final_probe
        return result

    permit.rename_without_replace = rename_then_observe
    try:
        published = permit.publish(operation, token, verify)
    except OSError as exc:
        fault = exc.winerror
    except ValueError as exc:
        fault = str(exc)
    finally:
        permit.rename_without_replace = original_rename
    assert checks == 2 and not list(operation.glob("*.pending"))
    if mode == "success":
        assert fault is None and final_probe == {"read": 32}
        files = permit.WindowsFiles()
        with files.reader(target) as (handle, stream):
            assert files.identity(handle) == published and stream.read() == token
    elif mode == "collision":
        assert fault in (80, 183) and published is None and final_probe is None
        assert target.read_bytes() == b"unchanged fixture occupant"
    else:
        assert fault == "PERMIT_BEFORE_RENAME" and published is None and final_probe is None
        assert not target.exists()
    return dict(prepublicationProbe=stage_probe, finalReadWhileHandleHeld=final_probe,
                confirmedSameFileAfterClose=published is not None, fault=fault, stageRemoved=True)


def main(scratch, output):
    scratch = scratch.resolve(strict=True)
    assert scratch.drive == "O:" and scratch.is_dir()
    results = {}
    with tempfile.TemporaryDirectory(dir=scratch, prefix="DSG-permit-file-") as directory:
        for mode in ("success", "collision", "permissionLost"):
            results[mode] = run(Path(directory) / mode, mode)
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump({"schema":"BKL046_API_PROBE_R4_EXCLUSIVE_PERMIT_FILE_V1", "cases":results,
                   "nativePjsrRuntimeTested":False,"pixInsightStarted":False,
                   "nativeAdmissionRequested":False}, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
