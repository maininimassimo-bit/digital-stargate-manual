"""Pass two exact permit requests between identified local Windows processes."""
import _winapi as win
from base64 import b64decode,b64encode
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import re
from time import monotonic

from conferma import OPERATION, PIPE_PREFIX, peer_pid, require, wire
from fonte_r4 import from_pairs
from pipe_locale import LocalPipe, FRAME_LIMIT, ERROR_MORE_DATA, complete

SCHEMA="BKL046_ZTF_SIGNER_PIPE_V1"
ACTIONS=("START_NATIVE","CLOSE_NATURAL")
SID=re.compile(r"S-1-(?:[0-9]+-){1,14}[0-9]+")
kernel=ct.WinDLL("kernel32",use_last_error=True)
advapi=ct.WinDLL("advapi32",use_last_error=True)
server_pid=kernel.GetNamedPipeServerProcessId
server_pid.argtypes=(w.HANDLE,ct.POINTER(w.ULONG))
server_pid.restype=w.BOOL
free=kernel.LocalFree
free.argtypes=(w.HLOCAL,)
free.restype=w.HLOCAL
convert=advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW
convert.argtypes=(w.LPCWSTR,w.DWORD,ct.POINTER(ct.c_void_p),ct.c_void_p)
convert.restype=w.BOOL


class SecurityAttributes(ct.Structure):
    _fields_=[("length",w.DWORD),("descriptor",ct.c_void_p),("inherit",w.BOOL)]


@contextmanager
def scoped_listener(endpoint,*,service_sid,client_sid):
    require(all(isinstance(value,str) and SID.fullmatch(value) for value in (service_sid,client_sid)),
            "ZTF_SIGNER_PIPE_SID")
    sd=ct.c_void_p()
    # Read, write data and attributes. FILE_CREATE_PIPE_INSTANCE is excluded from the client ACE.
    sddl=f"D:P(A;;GA;;;{service_sid})(A;;0x12018b;;;{client_sid})"
    if not convert(sddl,1,ct.byref(sd),None):
        raise ct.WinError(ct.get_last_error())
    try:
        attrs=SecurityAttributes(ct.sizeof(SecurityAttributes),sd,False)
        pipe=LocalPipe(endpoint,ct.addressof(attrs))
    finally:
        free(sd)
    with pipe:
        yield pipe


def decoded(raw):
    obj=json.loads(raw,object_pairs_hook=from_pairs)
    require(type(obj) is dict and wire(obj)==raw,"ZTF_SIGNER_PIPE_ENCODING")
    return obj


def check_request(body,scope,action):
    require(type(body) is dict and body.get("action")==action and
            all(body.get(key)==scope[key] for key in ("operation","reservation","session")) and
            scope["operation"]==OPERATION,"ZTF_SIGNER_PIPE_SCOPE")


def serve_permits(pipe,*,client,scope,read_live,emit,run_seconds):
    require(0<run_seconds<=3600,"ZTF_SIGNER_PIPE_DEADLINE")
    deadline=monotonic()+run_seconds
    def verify():
        client.check()
        require(peer_pid(pipe)==client.pid and read_live()==scope,"ZTF_SIGNER_PIPE_CLIENT")
    verify()
    for seq,action in enumerate(ACTIONS,1):
        raw=pipe.read_until(min(deadline,monotonic()+5) if seq==1 else deadline,verify)
        require(len(raw)<=2048,"ZTF_SIGNER_PIPE_FRAME")
        row=decoded(raw)
        require(set(row)=={"schema","seq","permit"} and row["schema"]==SCHEMA and
                type(row["seq"]) is int and row["seq"]==seq,"ZTF_SIGNER_PIPE_SEQUENCE")
        check_request(row["permit"],scope,action)
        packet=emit(dict(row["permit"]))
        require(type(packet) is bytes and 0<len(packet)<=2048,"ZTF_SIGNER_PIPE_PACKET")
        verify()
        pipe.send_bytes(wire(dict(schema=SCHEMA,seq=seq,requestSha256=sha256(raw).hexdigest(),
                                  packet=b64encode(packet).decode("ascii"))))
    acknowledgement=pipe.read_until(min(deadline,monotonic()+5),verify)
    require(acknowledgement==wire(dict(schema=SCHEMA,seq=len(ACTIONS),received=sha256(packet).hexdigest())),
            "ZTF_SIGNER_PIPE_ACK")
    return len(ACTIONS)


class PermitChannel:
    def __init__(self,endpoint,*,server,scope,read_live):
        require(isinstance(endpoint,str) and endpoint.startswith(PIPE_PREFIX) and
                re.fullmatch(r"[a-f0-9]{32}",endpoint[len(PIPE_PREFIX):]),"ZTF_SIGNER_PIPE_ENDPOINT")
        self._server=server
        self._scope=dict(scope)
        self._live=read_live
        self._handle=None
        self._sequence=0
        self._server.check()
        # SECURITY_SQOS_PRESENT with SECURITY_IDENTIFICATION blocks impersonation beyond identification.
        self._handle=win.CreateFile(endpoint,0x12018b,0,win.NULL,win.OPEN_EXISTING,
                                    win.FILE_FLAG_OVERLAPPED|0x110000,win.NULL)
        try:
            self._verify()
            win.SetNamedPipeHandleState(self._handle,win.PIPE_READMODE_MESSAGE,None,None)
        except BaseException:
            self.close()
            raise

    def _verify(self):
        require(self._handle is not None,"ZTF_SIGNER_PIPE_CLOSED")
        self._server.check()
        pid=w.ULONG()
        require(server_pid(self._handle,ct.byref(pid)) and pid.value==self._server.pid and
                self._live()==self._scope,"ZTF_SIGNER_PIPE_SERVER")

    def request(self,permit):
        try:
            self._verify()
            require(self._sequence<2,"ZTF_SIGNER_PIPE_SEQUENCE")
            check_request(permit,self._scope,ACTIONS[self._sequence])
            self._sequence+=1
            raw=wire(dict(schema=SCHEMA,seq=self._sequence,permit=permit))
            require(0<len(raw)<=2048,"ZTF_SIGNER_PIPE_FRAME")
            operation,_=win.WriteFile(self._handle,raw,overlapped=True)
            count,error=complete(operation,5000)
            require(count==len(raw) and error==0,"ZTF_SIGNER_PIPE_WRITE")
            operation,initial=win.ReadFile(self._handle,FRAME_LIMIT,overlapped=True)
            count,error=complete(operation,5000)
            require(initial!=ERROR_MORE_DATA and error==0 and 0<count<=FRAME_LIMIT,"ZTF_SIGNER_PIPE_REPLY")
            reply=decoded(operation.getbuffer())
            self._verify()
            require(set(reply)=={"schema","seq","packet","requestSha256"} and reply["schema"]==SCHEMA and
                    type(reply["seq"]) is int and reply["seq"]==self._sequence and
                    reply["requestSha256"]==sha256(raw).hexdigest(),"ZTF_SIGNER_PIPE_REPLY_SCOPE")
            packet=b64decode(reply["packet"],validate=True)
            require(0<len(packet)<=2048 and reply["packet"]==b64encode(packet).decode("ascii"),
                    "ZTF_SIGNER_PIPE_PACKET")
            if self._sequence==len(ACTIONS):
                acknowledgement=wire(dict(schema=SCHEMA,seq=self._sequence,received=sha256(packet).hexdigest()))
                operation,_=win.WriteFile(self._handle,acknowledgement,overlapped=True)
                count,error=complete(operation,5000)
                require(count==len(acknowledgement) and error==0,"ZTF_SIGNER_PIPE_ACK")
            return packet
        except BaseException:
            self.close()
            raise

    def close(self):
        if self._handle is not None:
            handle,self._handle=self._handle,None
            win.CloseHandle(handle)

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()
