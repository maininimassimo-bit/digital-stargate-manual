import ctypes as c
from ctypes import wintypes as w
import json
a=c.WinDLL("advapi32",use_last_error=True)
a.OpenSCManagerW.argtypes=[w.LPCWSTR,w.LPCWSTR,w.DWORD]
a.OpenSCManagerW.restype=w.HANDLE
a.OpenServiceW.argtypes=[w.HANDLE,w.LPCWSTR,w.DWORD]
a.OpenServiceW.restype=w.HANDLE
a.CloseServiceHandle.argtypes=[w.HANDLE]
a.CloseServiceHandle.restype=w.BOOL
manager=a.OpenSCManagerW(None,None,1)
if not manager: raise c.WinError(c.get_last_error())
rights={}
try:
    for label,flag in (("queryStatus",4),("readControl",0x20000),("start",0x10)):
        c.set_last_error(0)
        handle=a.OpenServiceW(manager,"DSGMarsPjsrIssuer",flag)
        rights[label]=0 if handle else c.get_last_error()
        if handle and not a.CloseServiceHandle(handle): raise c.WinError(c.get_last_error())
finally:
    if not a.CloseServiceHandle(manager): raise c.WinError(c.get_last_error())
print(json.dumps(rights))
