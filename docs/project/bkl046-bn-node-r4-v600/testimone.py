"""Offline R4 fixture. The guard can only write inside the dedicated O: lab."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import sys
from types import ModuleType

R4_PIN = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
WIN32_PIN = "7716189c5c9d59af1338ea76454f8f4090759fee799d7ba0cb8543f0a1ab0df3"

def load(name, file, pin):
    raw = Path(file).read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError(f"{name}_PIN_MISMATCH")
    module = ModuleType(name)
    exec(compile(raw, name, "exec"), module.__dict__)
    return module

def guard(file, scratch, operation):
    target = Path(scratch).resolve(strict=True)
    if target.parent != Path("O:/BKL046-BN-node-r4-lab-v600").resolve(strict=True):
        raise ValueError("SCRATCH_DIRECTORY_REQUIRED")
    r4 = load("installed_r4", file, R4_PIN)
    with r4.original_caller() as caller:
        return r4.serve_bound("BKL-046", operation, target, r4.scan_pixinsight, caller)

def parent(file, operation, scenario):
    source = load("witness_observer", file, WIN32_PIN)
    source.kernel.GetCurrentProcess.restype = wintypes.HANDLE
    times = [wintypes.FILETIME() for _ in range(4)]
    if not source.kernel.GetProcessTimes(source.kernel.GetCurrentProcess(),
                                         *(ctypes.byref(t) for t in times)):
        raise ctypes.WinError(ctypes.get_last_error())
    birth = str(source.filetime(times[0]))
    pid = os.getpid()
    msvcrt.setmode(3, os.O_BINARY)
    with os.fdopen(3, "wb", buffering=0) as pipe:
        frame = f"{pid} {birth}\n".encode("ascii")
        if pipe.write(frame) != len(frame):
            raise OSError("FD3_SHORT_WRITE")
    raw = sys.stdin.buffer.read(1025)
    if not raw:
        return 2
    if len(raw) > 1024 or not raw.endswith(b"\n") or raw.count(b"\n") != 1:
        raise ValueError("BARRIER_WRONG_FRAME")
    scope = json.loads(raw)
    if (scope["protocol"], scope["operation"], scope["pid"], scope["creationFiletime"]) != (
            "BKL046_BN_PARENT_BARRIER_V1", operation, pid, birth):
        raise ValueError("BARRIER_IDENTITY_MISMATCH")
    witness = source.witness(37 if scenario == "parent-failure" else 0)
    print(json.dumps({"scope": scope, "witness": witness}, separators=(",", ":")), flush=True)
    return 7 if scenario == "parent-failure" else 0

if __name__ == "__main__":
    if os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED":
        raise RuntimeError("DSG_SHARED_REQUIRED")
    mode, *args = sys.argv[1:]
    raise SystemExit({"guard": guard, "parent": parent}[mode](*args))
