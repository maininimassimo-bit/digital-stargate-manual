import ctypes as c
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import secrets
import sys


def bind(dll,name,result,*args):
    f=getattr(dll,name)
    f.restype=result
    f.argtypes=args
    return f


def checked(value):
    if not value:
        raise c.WinError(c.get_last_error())
    return value


def main(out):
    assert os.environ["COMPUTERNAME"].upper()=="DSG-SHARED"
    k=c.WinDLL("kernel32",use_last_error=True)
    a=c.WinDLL("advapi32",use_last_error=True)
    u=c.WinDLL("user32",use_last_error=True)
    process=bind(k,"GetCurrentProcess",w.HANDLE)
    close=bind(k,"CloseHandle",w.BOOL,w.HANDLE)
    open_token=bind(a,"OpenProcessToken",w.BOOL,w.HANDLE,w.DWORD,c.POINTER(w.HANDLE))
    token_info=bind(a,"GetTokenInformation",w.BOOL,w.HANDLE,w.DWORD,c.c_void_p,w.DWORD,c.POINTER(w.DWORD))
    token=w.HANDLE()
    checked(open_token(process(),8,c.byref(token)))
    try:
        elevated,kind,size=w.DWORD(),w.DWORD(),w.DWORD()
        checked(token_info(token,20,c.byref(elevated),c.sizeof(elevated),c.byref(size)))
        checked(token_info(token,18,c.byref(kind),c.sizeof(kind),c.byref(size)))
        assert elevated.value==0 and kind.value==3
    finally:
        checked(close(token))

    create=bind(u,"CreateWindowStationW",w.HANDLE,w.LPCWSTR,w.DWORD,w.DWORD,c.c_void_p)
    close_station=bind(u,"CloseWindowStation",w.BOOL,w.HANDLE)
    get_current=bind(u,"GetProcessWindowStation",w.HANDLE)
    restore=bind(u,"SetProcessWindowStation",w.BOOL,w.HANDLE)
    # The unique test name must be new or creation fails. No existing object is opened.
    station=checked(get_current())
    name="DSGBKL046Witness"+secrets.token_hex(12)
    c.set_last_error(0)
    candidate=create(name,1,0x20001,None)
    err=c.get_last_error() if not candidate else 0
    if candidate:
        try:
            if get_current()!=station:
                checked(restore(station))
        finally:
            checked(close_station(candidate))
    assert get_current()==station
    report=dict(schema="BKL046_R18_NAMED_STATION_ORDINARY_TOKEN_PROBE_V1",host=os.environ["COMPUTERNAME"],
                tokenElevation=elevated.value,tokenElevationType=kind.value,
                api="CreateWindowStationW",createOnly=True,requestedAccess=0x20001,
                namedStationCreated=bool(candidate),win32=err,originalStationRestored=True,
                activeDesktopSwitched=False,canonicalRegistryOpened=False,admissionRequested=False,
                nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,sort_keys=True,indent=2)
        stream.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
