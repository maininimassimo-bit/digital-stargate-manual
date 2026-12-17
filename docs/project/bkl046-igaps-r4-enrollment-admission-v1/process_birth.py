"""Read a Windows process creation FILETIME without narrowing the integer."""
import ctypes
from ctypes import wintypes
import sys
k=ctypes.WinDLL("kernel32",use_last_error=True)
k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
k.OpenProcess.restype=wintypes.HANDLE
k.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
k.GetProcessTimes.restype=wintypes.BOOL
k.CloseHandle.argtypes=[wintypes.HANDLE]
k.CloseHandle.restype=wintypes.BOOL
handle=k.OpenProcess(0x1000,False,int(sys.argv[1]))
if not handle:
    raise ctypes.WinError(ctypes.get_last_error())
try:
    times=[wintypes.FILETIME() for _ in range(4)]
    if not k.GetProcessTimes(handle,*(ctypes.byref(t) for t in times)):
        raise ctypes.WinError(ctypes.get_last_error())
    print((times[0].dwHighDateTime<<32)|times[0].dwLowDateTime)
finally:
    if not k.CloseHandle(handle):
        raise ctypes.WinError(ctypes.get_last_error())
