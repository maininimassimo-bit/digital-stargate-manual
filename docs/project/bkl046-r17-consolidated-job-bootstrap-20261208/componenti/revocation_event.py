"""One private manual-reset kernel event and its wait-only view."""
import ctypes as c
from ctypes import wintypes as w

from .job_api import bind, checked

create_event=bind("CreateEventW",w.HANDLE,c.c_void_p,w.BOOL,w.BOOL,w.LPCWSTR)
set_event=bind("SetEvent",w.BOOL,w.HANDLE)
wait_event=bind("WaitForSingleObject",w.DWORD,w.HANDLE,w.DWORD)


def private_event():
    return checked(create_event(None,True,False,None))


def signal(handle):
    checked(set_event(handle))


def require_not_revoked(handle):
    result=wait_event(handle,0)
    if result==0:
        raise RuntimeError("CUSTODIAN_EXECUTION_REVOKED")
    if result!=258:
        if result==0xffffffff:
            raise c.WinError(c.get_last_error())
        raise RuntimeError("CUSTODIAN_REVOCATION_WAIT_UNCERTAIN")
