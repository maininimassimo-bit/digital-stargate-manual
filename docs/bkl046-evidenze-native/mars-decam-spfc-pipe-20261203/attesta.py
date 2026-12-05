"""Check the Win32 peer of an already accepted local pipe before reading a frame."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import re
from types import MappingProxyType

FIELD={"Orion":1,"M20":2}
SCOPE={"operation","reservation","session","request","nonce","descriptorSha256","field","invocation"}
HEX=re.compile("[a-f0-9]{64}")

def require(value,objective):
    if not value:
        raise ValueError(objective)

def encode(data):
    return json.dumps(data,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")

def unique(pairs):
    result=dict(pairs)
    require(len(result)==len(pairs),"DECAM_PIPE_DUPLICATE_KEY")
    return result

class OriginalPeer:
    def __init__(self,producer,*,launch_facts,scope,assert_admitted):
        expected=dict(launch_facts)
        require(set(expected)=={"pid","creationFiletime","session","exe"} and
                type(expected["pid"]) is int and expected["pid"]>0 and
                type(expected["session"]) is int and expected["session"]>0 and
                isinstance(expected["creationFiletime"],str) and expected["creationFiletime"].isdigit() and
                isinstance(expected["exe"],str) and expected["exe"],"DECAM_PIPE_LAUNCH_IDENTITY")
        require(set(scope)==SCOPE-{"field","invocation"} and scope["session"]==expected["session"] and
                type(scope["session"]) is int and scope["operation"]=="BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001" and
                HEX.fullmatch(scope["descriptorSha256"]) and re.fullmatch("[a-f0-9]{32}",scope["nonce"]),
                "DECAM_PIPE_SCOPE")
        require(callable(assert_admitted),"DECAM_PIPE_ADMISSION_CHECK")
        self._producer=producer
        self._facts=MappingProxyType(expected)
        self._scope=MappingProxyType(dict(scope))
        self._admitted=assert_admitted
        self._next=1
        self._failed=False
        api=ct.WinDLL("kernel32",use_last_error=True)
        self._peer=api.GetNamedPipeClientProcessId
        self._peer.argtypes=[w.HANDLE,ct.POINTER(w.ULONG)]
        self._peer.restype=w.BOOL
        self._check_live()

    def _check_live(self):
        require(self._admitted(self._scope) is True,"DECAM_PIPE_ADMISSION")
        require(self._producer.observe()==self._facts,"DECAM_PIPE_ORIGINAL_CHANGED")

    def _peer_pid(self,connection):
        pid=w.ULONG()
        if not self._peer(connection.fileno(),ct.byref(pid)):
            raise ct.WinError(ct.get_last_error())
        return pid.value

    def check_spfc(self,connection,field):
        require(not self._failed and FIELD.get(field)==self._next,"DECAM_PIPE_SPFC_ORDER")
        self._check_live()
        require(self._peer_pid(connection)==self._facts["pid"],"DECAM_PIPE_WRONG_CLIENT")

    def check_continuation(self,connection):
        require(not self._failed and self._next==2,"DECAM_PIPE_CONTINUATION_ORDER")
        self._check_live()
        require(self._peer_pid(connection)==self._facts["pid"],"DECAM_PIPE_WRONG_CLIENT")

    def authenticate(self,connection,*,field,invocation,reply_sha256,seconds=3):
        require(not self._failed and FIELD.get(field)==self._next and 0<seconds<=5,
                "DECAM_PIPE_ORDER")
        require(isinstance(invocation,str) and invocation and HEX.fullmatch(reply_sha256),"DECAM_PIPE_EXPECTED_FRAME")
        self._failed=True
        self._check_live()
        require(self._peer_pid(connection)==self._facts["pid"],"DECAM_PIPE_WRONG_CLIENT")
        require(connection.poll(seconds),"DECAM_PIPE_DEADLINE")
        raw=connection.recv_bytes(4096)
        body=json.loads(raw,object_pairs_hook=unique)
        expected=dict(self._scope,field=field,invocation=invocation,
                      schema="BKL046_DECAM_ORIGINAL_OUTPUT_FRAME_V1",sequence=self._next,replySha256=reply_sha256)
        require(raw==encode(expected) and body==expected,"DECAM_PIPE_FRAME_BINDING")
        require(self._peer_pid(connection)==self._facts["pid"],"DECAM_PIPE_WRONG_CLIENT")
        self._check_live()
        self._next+=1
        self._failed=False
        return sha256(raw).hexdigest()