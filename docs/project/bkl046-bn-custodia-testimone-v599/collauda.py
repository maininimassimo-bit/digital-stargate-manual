"""Nested process rehearsal using the installed R4 observer and Win32 v598."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from types import ModuleType
from uuid import uuid4

R4_PIN = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
WIN32_PIN = "7716189c5c9d59af1338ea76454f8f4090759fee799d7ba0cb8543f0a1ab0df3"

def load(name, path, pin):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError(f"{name}_PIN_MISMATCH")
    module = ModuleType(name)
    exec(compile(raw, name, "exec"), module.__dict__)
    return module

def child_main(windows, operation, reservation, parent_code, child_code):
    if json.load(sys.stdin) != {"operation": operation, "reservation": reservation}:
        raise ValueError("SCOPE_MISMATCH")
    child = windows.witness(child_code)
    print(json.dumps({"operation": operation, "reservation": reservation,
                      "parentPid": os.getpid(), "witness": child}), flush=True)
    return parent_code

def exercise(r4, windows, win_path, parent_code, child_code, tampered=False):
    operation, reservation = uuid4().hex, str(uuid4())
    now = wintypes.FILETIME()
    clock = ctypes.WinDLL("kernel32").GetSystemTimeAsFileTime
    clock.argtypes = [ctypes.POINTER(wintypes.FILETIME)]
    clock.restype = None
    clock(ctypes.byref(now))
    earliest = windows.filetime(now)
    command = [sys.executable, "-I", "-S", "-B", __file__, "parent", win_path,
               operation, reservation, str(parent_code), str(child_code)]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW) as parent:
        guardian = None
        try:
            caller = os.getpid()
            held = windows.OriginalProcess(parent)
            guardian = r4.OriginalProcess(parent.pid, caller, earliest)
            expected = {"pid": parent.pid, "creationFiletime": held.creation, "callerPid": caller}
            if guardian.identity != expected:
                raise ValueError("R4_PARENT_BINDING_MISMATCH")
            try:
                guardian.exit_code()
            except RuntimeError as error:
                if str(error) != "ORIGINAL_PARENT_NOT_EXITED":
                    raise
            else:
                raise AssertionError("PREMATURE_R4_EXIT_ACCEPTED")
            barrier = {"operation": operation, "reservation": str(uuid4()) if tampered else reservation}
            stdout, stderr = parent.communicate(json.dumps(barrier).encode(), timeout=12)
            parent_fact = held.exit(parent.pid, str(held.creation))
            if guardian.exit_code() != parent_fact["exitCode"] or parent.returncode != parent_fact["exitCode"]:
                raise AssertionError("R4_PARENT_EXIT_DIFFERS")
            if tampered:
                if stdout or b"SCOPE_MISMATCH" not in stderr or parent.returncode != 1:
                    raise AssertionError("ALTERED_BARRIER_ACCEPTED")
                return {"scenario": "wrongReservation", "childReceiptIssued": False,
                        "parentExitCode": parent.returncode}
            response = json.loads(stdout)
            if stderr or (response["operation"], response["reservation"], response["parentPid"]) != (
                    operation, reservation, parent.pid):
                raise ValueError("CHILD_SCOPE_MISMATCH")
            child = response["witness"]
            ancestry = int(parent_fact["creationFiletime"]), int(child["creationFiletime"]), \
                int(child["exitFiletime"]), int(parent_fact["exitFiletime"])
            p_start, c_start, c_end, p_end = ancestry
            if (not earliest <= p_start <= c_start < c_end <= p_end or child["pid"] == parent.pid
                    or child["exitCode"] != child_code or parent.returncode != parent_code):
                raise AssertionError("NESTED_EXIT_FACTS_MISMATCH")
            return {"scenario": "nested", "operation": operation, "reservation": reservation,
                    "originalParent": {**parent_fact, "callerPid": caller}, "witness": child,
                    "r4ObserverExitMatches": True}
        finally:
            if guardian is not None:
                guardian.close()
            if parent.poll() is None:
                parent.kill()
                parent.wait(timeout=5)

def main(args):
    if os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED":
        raise RuntimeError("DSG_SHARED_REQUIRED")
    mode, win_path, *rest = args
    windows = load("win32", win_path, WIN32_PIN)
    if mode == "parent":
        operation, reservation, parent_code, child_code = rest
        return child_main(windows, operation, reservation, int(parent_code), int(child_code))
    if mode != "exercise":
        raise ValueError("MODE_INVALID")
    r4 = load("r4", rest[0], R4_PIN)
    cases = [exercise(r4, windows, win_path, 0, 0),
             exercise(r4, windows, win_path, 37, 259),
             exercise(r4, windows, win_path, 0, 0, tampered=True)]
    print(json.dumps({"schema": "BKL046-BN-nested-custody-witness-v1",
                      "cases": cases, "fixture": True,
                      "productionRegistryAccessed": False, "admissionRequested": False,
                      "pixInsightStarted": False, "scientificClosures": 0}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
