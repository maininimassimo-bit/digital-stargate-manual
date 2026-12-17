"""Run the pinned guardian on local scratch, or query one live process birth time."""

import ctypes
from ctypes import wintypes
from hashlib import sha256
from pathlib import Path
import sys
import tempfile


SOURCE = Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1\coordinator.py")
PIN = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"


def get_stamp(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel.GetProcessTimes.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        times = [wintypes.FILETIME() for _ in range(4)]
        if not kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
            raise ctypes.WinError(ctypes.get_last_error())
        return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
    finally:
        kernel.CloseHandle(handle)


def guardian(folder, operation):
    state = Path(folder).resolve(strict=True)
    if (state.parent.parent != Path(tempfile.gettempdir()).resolve()
            or not state.parent.name.startswith("BKL046-API-R4-combined-")
            or state.name not in ("success", "wrongStamp", "parentMissing", "parentNonzero")
            or any(state.iterdir())):
        raise ValueError("Replica directory is not an empty local fixture")
    raw = SOURCE.read_bytes()
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Installed coordinator differs")
    namespace = {"__name__": "r4_fixture"}
    exec(compile(raw, str(SOURCE), "exec"), namespace)
    return namespace["serve"]("BKL-051", operation, state, namespace["scan_pixinsight"])


if __name__ == "__main__":
    mode, *args = sys.argv[1:]
    if mode == "stamp" and len(args) == 1:
        print(get_stamp(int(args[0])))
    elif mode == "guardian" and len(args) == 2:
        sys.exit(guardian(*args))
    else:
        raise ValueError("Unexpected helper arguments")
