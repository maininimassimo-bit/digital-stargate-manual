"""Read identity and exit from the original Windows Popen handle."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.GetProcessId.argtypes = [wintypes.HANDLE]
kernel.GetProcessId.restype = wintypes.DWORD
kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
kernel.GetProcessTimes.restype = wintypes.BOOL
kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel.WaitForSingleObject.restype = wintypes.DWORD
kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
kernel.GetExitCodeProcess.restype = wintypes.BOOL

def filetime(value):
    return (value.dwHighDateTime << 32) | value.dwLowDateTime

class OriginalProcess:
    def __init__(self, process):
        self.process = process
        self.handle = int(process._handle)
        self.pid = kernel.GetProcessId(self.handle)
        if not self.pid:
            raise ctypes.WinError(ctypes.get_last_error())
        if self.pid != process.pid:
            raise ValueError("ORIGINAL_PID_MISMATCH")
        if self.signaled():
            raise ValueError("ORIGINAL_ALREADY_EXITED")
        self.creation, _ = self.times()

    def signaled(self):
        result = kernel.WaitForSingleObject(self.handle, 0)
        if result == 0xFFFFFFFF:
            raise ctypes.WinError(ctypes.get_last_error())
        if result not in (0, 258):
            raise ValueError("UNEXPECTED_WAIT_RESULT")
        return result == 0

    def times(self):
        times = [wintypes.FILETIME() for _ in range(4)]
        if not kernel.GetProcessTimes(self.handle, *(ctypes.byref(t) for t in times)):
            raise ctypes.WinError(ctypes.get_last_error())
        return filetime(times[0]), filetime(times[1])

    def exit(self, expected_pid, expected_creation):
        if (expected_pid != self.pid or expected_creation != str(self.creation)
                or self.process.pid != self.pid or int(self.process._handle) != self.handle):
            raise ValueError("ORIGINAL_IDENTITY_MISMATCH")
        if not self.signaled():
            raise ValueError("ORIGINAL_STILL_RUNNING")
        creation, end = self.times()
        if creation != self.creation or end <= creation:
            raise ValueError("INVALID_ORIGINAL_TIMES")
        code = wintypes.DWORD()
        if not kernel.GetExitCodeProcess(self.handle, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        return dict(pid=self.pid, creationFiletime=str(creation),
                    exitFiletime=str(end), exitCode=code.value)

def reject(observed, pid, creation, expected):
    try:
        observed.exit(pid, creation)
    except ValueError as exc:
        if str(exc) != expected:
            raise
    else:
        raise AssertionError(expected)

def witness(code):
    with subprocess.Popen(
        [sys.executable, "-I", "-S", "-B", "-c",
         "import sys; sys.stdin.buffer.readline(); raise SystemExit(int(sys.argv[1]))",
         str(code)],
        stdin=subprocess.PIPE,
        creationflags=subprocess.CREATE_NO_WINDOW,
    ) as child:
        try:
            observed = OriginalProcess(child)
            birth = str(observed.creation)
            reject(observed, child.pid, birth, "ORIGINAL_STILL_RUNNING")
            reject(observed, child.pid, str(observed.creation + 1), "ORIGINAL_IDENTITY_MISMATCH")
            reject(observed, child.pid + 1, birth, "ORIGINAL_IDENTITY_MISMATCH")
        finally:
            child.stdin.close()
            reported = child.wait(timeout=10)
        facts = observed.exit(child.pid, birth)
        if facts["exitCode"] != code or reported != code:
            raise AssertionError("EXIT_CODE_MISMATCH")
        return facts

if __name__ == "__main__":
    if os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED":
        raise RuntimeError("DSG_SHARED_REQUIRED")
    print(json.dumps(dict(
        schema="BKL046-BN-original-handle-witness-v1",
        host=os.environ["COMPUTERNAME"],
        pythonSha256=hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest(),
        witnesses=[witness(code) for code in (0, 37, 259)],
        negatives=["running", "wrongCreation", "wrongPid"],
        pixInsightStarted=False,
        productionRegistryAccessed=False,
        admissionRequested=False,
        scientificClosures=0,
    ), indent=2))
