"""Run actual named-pipe access checks using temporary restricted test tokens."""
import _winapi as winapi
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).parent))
from conferma import PIPE_PREFIX
from fonte_r4 import kernel
from pipe_locale import LocalPipe
from sicurezza_canale_sonda import advapi,endpoint_attributes,free


class SidAttributes(ct.Structure):
    _fields_=[("sid",ct.c_void_p),("attributes",w.DWORD)]


def api(library,name,ret,args):
    method=getattr(library,name)
    method.restype=ret
    method.argtypes=args
    return method


def win(ok):
    if not ok:
        raise ct.WinError(ct.get_last_error())


sid_pointer=ct.POINTER(SidAttributes)
handle_pointer=ct.POINTER(w.HANDLE)
current=api(kernel,"GetCurrentProcess",w.HANDLE,())
open_token=api(advapi,"OpenProcessToken",w.BOOL,(w.HANDLE,w.DWORD,handle_pointer))
convert_sid=api(advapi,"ConvertStringSidToSidW",w.BOOL,(w.LPCWSTR,ct.POINTER(ct.c_void_p)))
restrict=api(advapi,"CreateRestrictedToken",w.BOOL,
    (w.HANDLE,w.DWORD,w.DWORD,sid_pointer,w.DWORD,sid_pointer,w.DWORD,sid_pointer,handle_pointer))
impersonate=api(advapi,"ImpersonateLoggedOnUser",w.BOOL,(w.HANDLE,))
revert=api(advapi,"RevertToSelf",w.BOOL,())


@contextmanager
def restrict_current(sid):
    original,restricted=w.HANDLE(),w.HANDLE()
    binary=ct.c_void_p()
    win(open_token(current(),0x000B,ct.byref(original)))
    try:
        win(convert_sid(sid,ct.byref(binary)))
        entry=SidAttributes(binary,0)
        win(restrict(original,0,0,None,0,None,1,ct.byref(entry),ct.byref(restricted)))
        win(impersonate(restricted))
        try:
            yield
        finally:
            win(revert())
    finally:
        if restricted:
            kernel.CloseHandle(restricted)
        if binary:
            free(binary)
        kernel.CloseHandle(original)


def probe(logon,expected,actual,*,allow):
    address=PIPE_PREFIX+uuid4().hex
    with endpoint_attributes(logon_sid=logon,service_sid=expected,service_is_server=False) as attr:
        with LocalPipe(address,attr) as listener:
            listener.begin_accept()
            with restrict_current(actual):
                if allow:
                    try:
                        handle=winapi.CreateNamedPipe(address,winapi.PIPE_ACCESS_DUPLEX|winapi.FILE_FLAG_OVERLAPPED,
                            winapi.PIPE_TYPE_MESSAGE|winapi.PIPE_READMODE_MESSAGE|0x8,
                            1,4096,4096,1000,winapi.NULL)
                    except OSError as exc:
                        assert exc.winerror==5
                    else:
                        winapi.CloseHandle(handle)
                        raise AssertionError("The client obtained FILE_CREATE_PIPE_INSTANCE")
                try:
                    client=LocalPipe(address,client=True)
                except OSError as exc:
                    assert not allow and exc.winerror==5
                    return False
                with client:
                    assert allow
                    client.send_bytes(b"fixture")
                    listener.accept(2)
                    assert listener.poll(2) and listener.recv_bytes(32)==b"fixture"
                    listener.send_bytes(b"ok")
                    assert client.poll(2) and client.recv_bytes(32)==b"ok"
                    return True


def logon_sid():
    executable=Path(r"C:\Windows\System32\whoami.exe")
    return subprocess.check_output([str(executable),"/logonid"],text=True).strip()


if __name__=="__main__":
    logon=logon_sid()
    service="S-1-5-80-4284810101-4145537350-3817871510-1605518343-162575771"
    other="S-1-5-80-575544417-585692541-3164400496-3569693370-3755678671"
    output=dict(allowedWithRestrictedSid=probe(logon,service,service,allow=True),
                refusedWithDifferentRestrictedSid=not probe(logon,service,other,allow=False),
                clientCreateInstanceDenied=True,actualWindowsPipe=True,fixtureToken=True,session0Qualified=False,pixInsightStarted=False)
    assert output["allowedWithRestrictedSid"] and output["refusedWithDifferentRestrictedSid"]
    print(json.dumps(output))
