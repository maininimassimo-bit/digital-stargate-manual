"""Single local request and response, with Windows endpoint identity, ACL and deadlines."""
import _winapi as win
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
from pathlib import Path
import re
from time import monotonic

SOURCE=Path("O:/BKL046-MARS-PJSR-padre-nativo-v359/pipe_avvio.py")
raw=SOURCE.read_bytes()
if sha256(raw).hexdigest()!="5866569f58d5149babfe5bced2c9e0f6786171b18c102c875bf788c9a1d7f98e":
    raise ValueError("PJSR_BROKER_PIPE_IO_PIN")
helpers={}
exec(compile(raw,str(SOURCE),"exec"),helpers)
complete=helpers["complete"]
limit=4096
address=r"\\.\pipe\DSG-MARS-DECAM-Observer-v3"
kernel=ct.WinDLL("kernel32",use_last_error=True)
security=ct.WinDLL("advapi32",use_last_error=True)
INVALID_HANDLE=ct.c_void_p(-1).value


class SecurityAttributes(ct.Structure):
    _fields_=[("length",w.DWORD),("descriptor",ct.c_void_p),("inherit",w.BOOL)]


for dll,name,args,result in (
    (security,"ConvertStringSecurityDescriptorToSecurityDescriptorW",
        [w.LPCWSTR,w.DWORD,ct.POINTER(ct.c_void_p),ct.POINTER(w.ULONG)],w.BOOL),
    (kernel,"LocalFree",[ct.c_void_p],ct.c_void_p),
    (kernel,"CreateNamedPipeW",[w.LPCWSTR,w.DWORD,w.DWORD,w.DWORD,w.DWORD,w.DWORD,w.DWORD,
        ct.POINTER(SecurityAttributes)],w.HANDLE),
    (kernel,"CreateFileW",[w.LPCWSTR,w.DWORD,w.DWORD,ct.c_void_p,w.DWORD,w.DWORD,w.HANDLE],w.HANDLE),
    (kernel,"GetNamedPipeClientProcessId",[w.HANDLE,ct.POINTER(w.ULONG)],w.BOOL),
    (kernel,"GetNamedPipeServerProcessId",[w.HANDLE,ct.POINTER(w.ULONG)],w.BOOL),
):
    call=getattr(dll,name)
    call.argtypes=args
    call.restype=result


def need(ok,error):
    if not ok:
        raise ValueError(error)


def check_name(name,fixture):
    suffix=r"-fixture-" if fixture else "-"
    wanted=re.escape(address)+suffix+r"[a-f0-9]{32}"
    need(re.fullmatch(wanted,name),"PJSR_BROKER_PIPE_NAME")


def seconds_left(deadline):
    remaining=deadline-monotonic()
    if remaining<=0:
        raise TimeoutError("PJSR_BROKER_PIPE_DEADLINE")
    return max(1,round(remaining*1000))


def peer(handle,server_side):
    pid=w.ULONG()
    query=kernel.GetNamedPipeClientProcessId if server_side else kernel.GetNamedPipeServerProcessId
    if not query(handle,ct.byref(pid)):
        raise ct.WinError(ct.get_last_error())
    return pid.value


def assert_peer(handle,server_side,pid):
    need(type(pid) is int and pid>0 and peer(handle,server_side)==pid,"PJSR_BROKER_PIPE_PEER_PID")


def write(handle,body,deadline):
    need(type(body) is bytes and 0<len(body)<=limit,"PJSR_BROKER_PIPE_BODY")
    wait=seconds_left(deadline)
    operation,_=win.WriteFile(handle,body,overlapped=True)
    size,error=complete(operation,wait)
    need(error==0 and size==len(body),"PJSR_BROKER_PIPE_WRITE")


def read(handle,deadline):
    wait=seconds_left(deadline)
    operation,initial=win.ReadFile(handle,limit+1,overlapped=True)
    size,error=complete(operation,wait)
    need(initial!=234 and error==0 and 0<size<=limit,"PJSR_BROKER_PIPE_READ")
    result=bytes(operation.getbuffer())
    need(len(result)==size,"PJSR_BROKER_PIPE_READBACK")
    return result


@contextmanager
def serve(name,*,observer_sid,service_sid,fixture=False):
    check_name(name,fixture)
    account=r"S-1-5-21-(\d+-){3}\d+"
    service=r"S-1-5-80-(\d+-){4}\d+"
    need(re.fullmatch(account,observer_sid) and
         (service_sid==observer_sid if fixture else re.fullmatch(service,service_sid)),
         "PJSR_BROKER_PIPE_SID")
    # Only the observer creates the instance. The service gets data access and read attributes.
    sddl=f"D:P(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;{observer_sid})"
    if service_sid!=observer_sid:
        sddl+=f"(A;;0x100083;;;{service_sid})"
    pointer=ct.c_void_p()
    if not security.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl,1,ct.byref(pointer),None):
        raise ct.WinError(ct.get_last_error())
    try:
        attrs=SecurityAttributes(ct.sizeof(SecurityAttributes),pointer,False)
        # DUPLEX | OVERLAPPED | FIRST_PIPE_INSTANCE and MESSAGE | READMODE_MESSAGE | REJECT_REMOTE.
        handle=kernel.CreateNamedPipeW(name,0x40080003,0x0E,1,limit+1,limit+1,1000,ct.byref(attrs))
        if handle==INVALID_HANDLE:
            raise ct.WinError(ct.get_last_error())
    finally:
        kernel.LocalFree(pointer)
    try:
        yield handle
    finally:
        win.CloseHandle(handle)


def transact_server(handle,*,expected_client,respond,seconds=8,accept_seconds=8):
    need(0<seconds<=12,"PJSR_BROKER_PIPE_TIMEOUT")
    need(type(accept_seconds) in (int,float) and 0<accept_seconds<=86400,"DECAM_BROKER_WAIT_BOUND")
    wait=seconds_left(monotonic()+accept_seconds)
    operation=win.ConnectNamedPipe(handle,overlapped=True)
    _,error=complete(operation,wait)
    need(error in (0,535),"PJSR_BROKER_PIPE_CONNECT")
    deadline=monotonic()+seconds
    client=peer(handle,True)
    need(expected_client(client) is True,"PJSR_BROKER_PIPE_CLIENT_REJECTED")
    request=read(handle,deadline)
    assert_peer(handle,True,client)
    reply=respond(request,client)
    assert_peer(handle,True,client)
    write(handle,reply,deadline)
    acknowledgement=read(handle,deadline)
    assert_peer(handle,True,client)
    need(acknowledgement==sha256(reply).hexdigest().encode("ascii"),"PJSR_BROKER_PIPE_ACK")
    return client


def transact_client(name,request,*,expected_server,verify_reply,seconds=8,fixture=False):
    check_name(name,fixture)
    need(0<seconds<=12,"PJSR_BROKER_PIPE_TIMEOUT")
    deadline=monotonic()+seconds
    # Request data access and identification-level SQOS. The server cannot impersonate this client.
    handle=kernel.CreateFileW(name,0x100083,0,None,3,0x40110000,None)
    if handle==INVALID_HANDLE:
        raise ct.WinError(ct.get_last_error())
    try:
        assert_peer(handle,False,expected_server)
        write(handle,request,deadline)
        reply=read(handle,deadline)
        assert_peer(handle,False,expected_server)
        verified=verify_reply(reply)
        need(verified is True,"PJSR_BROKER_PIPE_REPLY_UNVERIFIED")
        write(handle,sha256(reply).hexdigest().encode("ascii"),deadline)
        return verified
    finally:
        win.CloseHandle(handle)
