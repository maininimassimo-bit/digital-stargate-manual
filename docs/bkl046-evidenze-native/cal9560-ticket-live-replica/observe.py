
import ctypes as c
from ctypes import wintypes as w
import sys
k=c.WinDLL("kernel32",use_last_error=True)
for name,result,args in (
    ("OpenProcess",w.HANDLE,(w.DWORD,w.BOOL,w.DWORD)),
    ("CloseHandle",w.BOOL,(w.HANDLE,)),
    ("WaitForSingleObject",w.DWORD,(w.HANDLE,w.DWORD)),
    ("GetProcessTimes",w.BOOL,(w.HANDLE,*([c.POINTER(w.FILETIME)]*4))),
):
    f=getattr(k,name)
    f.restype,f.argtypes=result,args
def facts(handle):
    values=[w.FILETIME() for _ in range(4)]
    if not k.GetProcessTimes(int(handle),*(c.byref(x) for x in values)):
        raise c.WinError(c.get_last_error())
    return [(x.dwHighDateTime<<32)|x.dwLowDateTime for x in values]

if __name__=="__main__":
    handle=k.OpenProcess(0x101000,False,int(sys.argv[1]))
    if not handle:
        sys.exit(1)
    try:
        sys.exit(0 if k.WaitForSingleObject(handle,0)==258 and str(facts(handle)[0])==sys.argv[2] else 1)
    finally:
        k.CloseHandle(handle)

