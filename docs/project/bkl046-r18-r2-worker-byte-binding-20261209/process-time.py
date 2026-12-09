"""Read the Windows creation FILETIME for a held process handle."""
import ctypes
from ctypes import wintypes


def creation_filetime(handle):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    get_times = kernel.GetProcessTimes
    get_times.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    get_times.restype = wintypes.BOOL
    created, exited, kernel_cpu, user_cpu = (wintypes.FILETIME() for _ in range(4))
    if not get_times(handle, ctypes.byref(created), ctypes.byref(exited),
                     ctypes.byref(kernel_cpu), ctypes.byref(user_cpu)):
        raise ctypes.WinError(ctypes.get_last_error())
    value = (created.dwHighDateTime << 32) | created.dwLowDateTime
    if not value:
        raise ValueError("PROCESS_CREATION_TIME_MISSING")
    return value
