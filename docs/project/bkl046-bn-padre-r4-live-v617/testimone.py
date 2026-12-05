"""Offline R4 fixture. The guard can only write inside the dedicated O: lab."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import msvcrt
import os
from secrets import token_hex
from pathlib import Path
import sys
from types import ModuleType
from uuid import UUID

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

def parent(file, operation, scenario, state_arg, archive_root, output_root, request_pin):
    state = Path(state_arg).resolve(strict=True)
    if state.parent != Path("O:/BKL046-BN-node-r4-lab-v600").resolve(strict=True):
        raise ValueError("SCRATCH_DIRECTORY_REQUIRED")
    root = Path(archive_root)
    stage = load("bn_stage",root/"BKL046-BN-staging-padre-v616/prepara.py",
                 "7e1d31e111b9882bf1318c647c476dd655d8593428ba45fef4818d36cd2dc40f")
    verifier = load("bn_r4_readback",root/"BKL046-BN-rilettura-rilascio-v603/rileggi.py",
                    "508b485bc363e82aaaf8ac51fade633a35dd67297a487a8e42bf9106f2c292d7")

    def verify_held():
        try:
            with verifier.locked_state(state):
                raise ValueError("GUARDIAN_LOCK_NOT_HELD")
        except OSError as error:
            if error.winerror != 32:
                raise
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
    verify_held()
    reservation = str(UUID(scope["reservation"]))
    records = (stage.read(state/"active.json",4096),
               stage.read(state/f"{reservation}-acquired.json",4096),
               stage.read(state/f"{reservation}-original.json",4096),
               (state/f"{reservation}-released.json").exists())
    identity = {"pid":pid,"callerPid":os.getppid(),"creationFiletime":birth}
    verified = stage.prepare_message(raw,{"operation":operation,"requestSha256":request_pin},
                                    identity,records)
    destination = Path(output_root)/(operation+"-"+reservation)
    pins = stage.stage(destination,stage.checked_payload(root,verified,token_hex(32)))
    verify_held()
    witness = source.witness(0)
    print(json.dumps({"scope":scope,"witness":witness,"staged":pins,"observedExclusiveGuard":True},
                     separators=(",", ":")), flush=True)
    return 0

if __name__ == "__main__":
    if os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED":
        raise RuntimeError("DSG_SHARED_REQUIRED")
    mode, *args = sys.argv[1:]
    raise SystemExit({"guard": guard, "parent": parent}[mode](*args))
