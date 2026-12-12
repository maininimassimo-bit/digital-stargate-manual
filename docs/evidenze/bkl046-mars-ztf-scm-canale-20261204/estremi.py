from base64 import b64decode,b64encode
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import sys
import types

SOURCE, ROOT, ROLE, NAME, SID=sys.argv[1:]
ROOT=Path(ROOT)
workload=types.ModuleType("candidate_workload")
src=ROOT/"workload.py"
exec(compile(src.read_bytes(),str(src),"exec"),workload.__dict__)
file=Path(SOURCE)
raw=file.read_bytes()
if sha256(raw).hexdigest()!="df1861203b5a5d5fe3b138065f92f2a516aa005b5e60dc522c539b6a31c8e2b3":
    raise ValueError("TEST_PIPE_PIN")
pipe=types.ModuleType("pinned_broker_pipe")
pipe.__file__=str(file)
exec(compile(raw,str(file),"exec"),pipe.__dict__)

def recv():
    row=sys.stdin.buffer.readline(16500)
    if not row or not row.endswith(b"\n") or len(row)>16499:
        raise ValueError("ZTF_TEST_CONTROL_BOUNDS")
    return json.loads(row)

def send(**row):
    print(json.dumps(row),flush=True)

def kernel_identity(handle,pid):
    calls=ct.WinDLL("kernel32",use_last_error=True)
    times=calls.GetProcessTimes
    times.argtypes=[w.HANDLE,*([ct.POINTER(w.FILETIME)]*4)]
    times.restype=w.BOOL
    wait=calls.WaitForSingleObject
    wait.argtypes=[w.HANDLE,w.DWORD]
    wait.restype=w.DWORD
    session=w.DWORD()
    values=[w.FILETIME() for _ in range(4)]
    if not times(handle,*(ct.byref(it) for it in values)) or not calls.ProcessIdToSessionId(pid,ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    return ((values[0].dwHighDateTime<<32)|values[0].dwLowDateTime,session.value,wait(handle,0))

def server():
    import _winapi
    with pipe.serve(NAME,service_sid=SID,operator_sid=SID,fixture=True) as endpoint:
        send(status="READY",phase=0)
        first=recv()
        pid=first["pid"]
        handle=_winapi.OpenProcess(0x101000,False,pid)
        try:
            expected=kernel_identity(handle,pid)
            if expected[1]<=0 or expected[2]!=258:
                raise ValueError("ZTF_TEST_ORIGINAL_SESSION")
            admission=True
            def signed(request):
                send(status="SIGN",request=request)
                reply=recv()
                nonlocal admission
                admission=reply.get("stillAdmitted",True)
                return b64decode(reply["bytes"],validate=True)
            def original(value):
                return value==pid and kernel_identity(handle,pid)==expected and first.get("acceptOriginal",True)
            def admitted(value):
                return value==first["reservation"] and admission
            host=workload.PermitWorkload(pipe=pipe,issuer=signed,peer_is_original=original,
                still_admitted=admitted,reservation=first["reservation"],enrollment_nonce=first["nonce"])
            try:
                if first.get("earlyClient"):
                    import time
                    time.sleep(0.35)
                send(status="COMPLETE",action=host.serve_next(endpoint))
                with pipe.serve(first["nextName"],service_sid=SID,operator_sid=SID,fixture=True) as second:
                    send(status="READY",phase=1)
                    send(status="COMPLETE",action=host.serve_next(second))
            except (OSError,ValueError) as error:
                send(status="RETAINED",reason=str(error),phase=host.phase)
                try:
                    host.serve_next(endpoint)
                except ValueError as fenced:
                    if str(fenced)!="ZTF_SVC_FENCED":
                        raise
                else:
                    raise ValueError("ZTF_TEST_UNFENCED")
        finally:
            _winapi.CloseHandle(handle)

def client():
    while True:
        config=recv()
        if config.get("complete") is True:
            return
        def verify(payload):
            send(status="REPLY",bytes=b64encode(payload).decode("ascii"))
            return recv()=={"verified":True}
        try:
            pipe.transact_client(config.get("name",NAME),b64decode(config["bytes"],validate=True),expected_server=config["pid"],
                                 verify_reply=verify,fixture=True)
        except (OSError,ValueError) as error:
            send(status="RETAINED",reason=str(error))
            return
        send(status="ACKNOWLEDGED")

if ROLE=="server":
    server()
elif ROLE=="client":
    client()
else:
    raise ValueError("TEST_PIPE_ROLE")
