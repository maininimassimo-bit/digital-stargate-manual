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
from ingresso_padre import local_facts
from fonte_r4 import from_pairs
from pipe_locale import LocalPipe, FRAME_LIMIT, ERROR_MORE_DATA, complete

SCHEMA="BKL046_ZTF_SIGNER_PIPE_V1"
ADMISSION_FIELDS={"operation","reservation","session","originalParentPid","activeSha256","originalSha256"}
CLAIM_FIELDS={"action","sessionNonce","claimSha256"}
UUID4=re.compile(r"[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}")
SHA256=re.compile(r"[a-f0-9]{64}")
NONCE=re.compile(r"[a-f0-9]{32}")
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


def verified_scope(scope):
    require(type(scope) is dict and set(scope)==ADMISSION_FIELDS and scope["operation"]==OPERATION and
        isinstance(scope["reservation"],str) and UUID4.fullmatch(scope["reservation"]) and
        type(scope["session"]) is int and scope["session"]>0 and
        type(scope["originalParentPid"]) is int and 0<scope["originalParentPid"]<=0xffffffff and
        all(isinstance(scope[k],str) and SHA256.fullmatch(scope[k]) for k in ("activeSha256","originalSha256")),
        "ZTF_SIGNER_PIPE_ADMISSION")
    return dict(scope)


def permit_endpoint(scope,claim):
    admission=verified_scope(scope)
    require(type(claim) is dict and set(claim)==CLAIM_FIELDS and claim["action"]=="ACQUIRE" and
        isinstance(claim["sessionNonce"],str) and NONCE.fullmatch(claim["sessionNonce"]) and
        isinstance(claim["claimSha256"],str) and SHA256.fullmatch(claim["claimSha256"]),
        "ZTF_SIGNER_PIPE_CLAIM")
    seed=wire(dict(schema=SCHEMA,admission=admission,claim=claim))
    return PIPE_PREFIX+sha256(seed).hexdigest()[:32]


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
    scope=verified_scope(scope)
    require(client.pid==scope["originalParentPid"] and client.session==scope["session"],"ZTF_SIGNER_PIPE_PARENT")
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


def serve_production_permits(*,authority,claim,service_sid,client_sid,emit,ready,run_seconds):
    """Serve the exact original admitted parent from the restricted signer identity."""
    from vault_dpapi import primitives,service_token

    _,reality,_=primitives()
    service_token("DSGMarsV13Operator",reality)
    require(0<run_seconds<=3600,"ZTF_SIGNER_PIPE_DEADLINE")
    deadline=monotonic()+run_seconds
    scope=verified_scope(authority.read())
    client=authority.original
    with scoped_listener(permit_endpoint(scope,claim),service_sid=service_sid,client_sid=client_sid) as pipe:
        def verify():
            client.check()
            require(authority.read()==scope,"ZTF_SIGNER_PIPE_PARENT")
        pipe.begin_accept()
        verify()
        ready()
        pipe.accept_until(deadline,verify)
        return serve_permits(pipe,client=client,scope=scope,read_live=authority.read,emit=emit,
            run_seconds=deadline-monotonic())


def production_channel(server,*,scope,claim,read_live):
    """Use the verified Session 0 witness for this exact admission and claim."""
    require(server.session==0,"ZTF_SIGNER_PIPE_SERVICE_SESSION")
    return PermitChannel(permit_endpoint(scope,claim),server=server,scope=scope,read_live=read_live)


class PermitChannel:
    def __init__(self,endpoint,*,server,scope,read_live):
        require(isinstance(endpoint,str) and endpoint.startswith(PIPE_PREFIX) and
                re.fullmatch(r"[a-f0-9]{32}",endpoint[len(PIPE_PREFIX):]),"ZTF_SIGNER_PIPE_ENDPOINT")
        self._server=server
        self._scope=verified_scope(scope)
        own=local_facts()
        require(own["pid"]==self._scope["originalParentPid"] and own["session"]==self._scope["session"],
                "ZTF_SIGNER_PIPE_PARENT")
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
