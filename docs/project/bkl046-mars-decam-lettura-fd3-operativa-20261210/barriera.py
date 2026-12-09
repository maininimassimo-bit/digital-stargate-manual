"""Publish the original Windows identity and receive one scoped R4 continuation."""

import ctypes
from ctypes import wintypes
import json
import msvcrt
import os
import re
import time


OPERATION="BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
CURRENT_SHA="da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd"
MANIFEST_SHA="61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150"
PROTOCOL="BKL046_DECAM_ORION_R4_FD3_HANDOFF_V1"
PIN=re.compile("[a-f0-9]{64}")
UUID4=re.compile("[0-9a-f]{8}-[0-9a-f]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[0-9a-f]{12}")
TOKEN=re.compile("[A-Za-z0-9_-]{1,128}")
ARMS=("original","gradientOnly","gradientAndSources")
MAX=4096


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def canonical(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")


def unique(pairs):
    value=dict(pairs)
    need(len(value)==len(pairs),"DECAM_FD3_DUPLICATE_KEY")
    return value


def same(actual, expected):
    return type(actual) is dict and actual.keys()==expected.keys() and all(
        type(actual[key]) is type(value) and actual[key]==value for key,value in expected.items())


def original_identity():
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.GetCurrentProcess.restype=wintypes.HANDLE
    kernel.GetProcessTimes.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
    kernel.GetProcessTimes.restype=wintypes.BOOL
    kernel.ProcessIdToSessionId.argtypes=[wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)]
    kernel.ProcessIdToSessionId.restype=wintypes.BOOL
    stamps=[wintypes.FILETIME() for _ in range(4)]
    session=wintypes.DWORD()
    pid=os.getpid()
    if not kernel.GetProcessTimes(kernel.GetCurrentProcess(),*(ctypes.byref(stamp) for stamp in stamps)) or (
        not kernel.ProcessIdToSessionId(pid,ctypes.byref(session))
    ):
        raise ctypes.WinError(ctypes.get_last_error())
    birth=stamps[0].dwHighDateTime<<32 | stamps[0].dwLowDateTime
    need(session.value>0 and birth>0,"DECAM_FD3_SESSION")
    return dict(pid=pid,callerPid=os.getppid(),creationFiletime=str(birth),session=session.value)


def announce(identity):
    frame=f'{identity["pid"]} {identity["creationFiletime"]}\n'.encode("ascii")
    need(len(frame)<=40,"DECAM_FD3_IDENTITY_FRAME")
    msvcrt.setmode(3,os.O_BINARY)
    with os.fdopen(3,"wb",buffering=0) as pipe:
        need(pipe.write(frame)==len(frame),"DECAM_FD3_SHORT_WRITE")


def receive(fd, *, seconds=45):
    """Consume only the initial frame. Keep stdin for the signed command exchange."""
    msvcrt.setmode(fd,os.O_BINARY)
    handle=msvcrt.get_osfhandle(fd)
    peek=ctypes.WinDLL("kernel32",use_last_error=True).PeekNamedPipe
    peek.argtypes=[wintypes.HANDLE,ctypes.c_void_p,wintypes.DWORD,ctypes.c_void_p,
                   ctypes.POINTER(wintypes.DWORD),ctypes.c_void_p]
    peek.restype=wintypes.BOOL
    pending=wintypes.DWORD()
    deadline=time.monotonic()+seconds
    payload=bytearray()
    while time.monotonic()<deadline:
        if not peek(handle,None,0,None,ctypes.byref(pending),None):
            error=ctypes.get_last_error()
            if error in (109,232,233):
                raise ValueError("DECAM_FD3_INPUT_ENDED")
            raise ctypes.WinError(error)
        if pending.value==0:
            time.sleep(.01)
            continue
        need(len(payload)+pending.value<=MAX,"DECAM_FD3_FRAME_OVERSIZE")
        chunk=os.read(fd,pending.value)
        need(len(chunk)==pending.value,"DECAM_FD3_SHORT_READ")
        payload.extend(chunk)
        if b"\n" in payload:
            need(payload.endswith(b"\n") and payload.count(b"\n")==1,"DECAM_FD3_INITIAL_FRAME")
            return bytes(payload[:-1])
    raise ValueError("DECAM_FD3_HANDOFF_DEADLINE")


def validate(raw, identity, subject_pin):
    message=json.loads(raw,object_pairs_hook=unique)
    fields={"protocol","subjectSha256","scope","ack","grant","guardian_pid","nonce","reviewed_ui","invocations"}
    need(type(message) is dict and set(message)==fields and raw==canonical(message)
         and message["protocol"]==PROTOCOL and message["subjectSha256"]==subject_pin,
         "DECAM_FD3_HANDOFF_SUBJECT")
    scope,ack,grant = item = (message[key] for key in ("scope","ack","grant"))
    guardian=message["guardian_pid"]
    need(all(type(row) is dict for row in item) and type(guardian) is int and guardian>0
         and len({guardian,identity["pid"],identity["callerPid"]})==3,"DECAM_FD3_HANDOFF_ROLES")
    reservation=scope.get("reservation")
    request=scope.get("request")
    need(type(reservation) is str and UUID4.fullmatch(reservation) and type(request) is str and TOKEN.fullmatch(request)
         and same(scope,dict(operation=OPERATION,reservation=reservation,request=request,session=identity["session"],
                             originalParentPid=identity["pid"],originalParentFiletime=identity["creationFiletime"])),
         "DECAM_FD3_HANDOFF_ORIGINAL")
    need(same(ack,dict(status="ORIGINAL_BOUND",pid=identity["pid"],callerPid=identity["callerPid"],
                       creationFiletime=identity["creationFiletime"])),"DECAM_FD3_HANDOFF_ACK")
    need(same(grant,dict(operation=OPERATION,reservation=reservation,guardianPid=guardian,milestone="BKL-046",
                         currentSha256=CURRENT_SHA,r4ManifestSha256=MANIFEST_SHA,
                         activeSha256=grant.get("activeSha256"),originalSha256=grant.get("originalSha256")))
         and all(type(grant[k]) is str and PIN.fullmatch(grant[k]) for k in ("activeSha256","originalSha256")),
         "DECAM_FD3_HANDOFF_GRANT")
    nonce,invocations=message["nonce"],message["invocations"]
    need(type(nonce) is str and re.fullmatch("[a-f0-9]{32}",nonce) and type(invocations) is dict
         and set(invocations)==set(ARMS) and all(type(token) is str and TOKEN.fullmatch(token)
                                               for token in invocations.values())
         and len(set(invocations.values()))==3 and type(message["reviewed_ui"]) is dict,
         "DECAM_FD3_HANDOFF_REQUEST")
    return {key:message[key] for key in fields-{"protocol","subjectSha256"}}


def bind_original(subject_pin):
    need(type(subject_pin) is str and PIN.fullmatch(subject_pin),"DECAM_FD3_SUBJECT_PIN")
    identity=original_identity()
    announce(identity)
    return validate(receive(0),identity,subject_pin)
