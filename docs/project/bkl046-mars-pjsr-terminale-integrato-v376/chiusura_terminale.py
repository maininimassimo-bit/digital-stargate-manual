"""Submit one ordinary close after an exact, durable intent and a fresh observation."""
import ctypes as ct
from ctypes import wintypes as w
import json
import msvcrt
import os
import re
from time import monotonic

kernel = ct.WinDLL("kernel32", use_last_error=True)
create = kernel.CreateFileW
create.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,ct.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
create.restype=w.HANDLE
kernel.CloseHandle.argtypes=[w.HANDLE]
kernel.CloseHandle.restype=w.BOOL
post = ct.WinDLL("user32", use_last_error=True).PostMessageW
post.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
post.restype=w.BOOL
HEX=re.compile("[a-f0-9]{64}")


def need(ok,error):
    if not ok:
        raise ValueError(error)


def close_once(intent, *, scope, grant, frame_sha256, expected_frame_sha256, observed, terminal_evidence, revalidate, deadline):
    need(intent.is_absolute() and intent.name=="close-intent.json","PJSR_CLOSE_INTENT_PATH")
    need(scope["operation"]=="BKL046_MARS_PJSR_PIPE_WITNESS_DSG_SHARED_1719_001" and
         grant["milestone"]=="BKL-046" and all(grant[k]==scope[k] for k in ("operation","reservation"))
         and observed["session"]==scope["session"] and 0<observed["pid"] and 0<observed["hwnd"]
         and observed["title"] and observed["windowClass"]
         and HEX.fullmatch(grant["activeSha256"]) and HEX.fullmatch(grant["originalSha256"]),
         "PJSR_CLOSE_SCOPE")
    need(frame_sha256==expected_frame_sha256 and HEX.fullmatch(frame_sha256),"PJSR_CLOSE_FRAME")
    need(type(terminal_evidence) is dict and set(terminal_evidence)=={"terminalEvidenceSha256","window"} and
         terminal_evidence["window"]==observed and type(terminal_evidence["terminalEvidenceSha256"]) is str and
         HEX.fullmatch(terminal_evidence["terminalEvidenceSha256"]),"PJSR_CLOSE_TERMINAL_EVIDENCE")
    need(0<deadline-monotonic()<=10,"PJSR_CLOSE_EXPIRED")
    need(revalidate()==observed,"PJSR_CLOSE_WINDOW")

    record=dict(schema="BKL046_PJSR_CLOSE_INTENT_V2",operation=scope["operation"],
                reservation=scope["reservation"],request=scope["request"],session=scope["session"],
                originalSha256=grant["originalSha256"],activeSha256=grant["activeSha256"],
                frameSha256=frame_sha256,terminalEvidenceSha256=terminal_evidence["terminalEvidenceSha256"],
                window=dict(observed))
    raw=(json.dumps(record,sort_keys=True,separators=(",",":"))+"\n").encode("utf-8")
    handle=create(str(intent),0xc0000000,1,None,1,0x00200000,None)
    if handle==ct.c_void_p(-1).value:
        error=ct.get_last_error()
        if error in (80,183):
            raise ValueError("PJSR_CLOSE_ALREADY_RECORDED")
        raise ct.WinError(error)
    try:
        fd=msvcrt.open_osfhandle(handle,os.O_BINARY|os.O_RDWR)
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    with os.fdopen(fd,"r+b",buffering=0) as file:
        need(file.write(raw)==len(raw),"PJSR_CLOSE_INTENT_WRITE")
        os.fsync(file.fileno())
        file.seek(0)
        need(file.read(len(raw)+1)==raw,"PJSR_CLOSE_INTENT_READBACK")
        need(revalidate()==observed,"PJSR_CLOSE_WINDOW")
        need(monotonic()<deadline,"PJSR_CLOSE_EXPIRED")
        if not post(observed["hwnd"],0x0010,0,0):
            raise ct.WinError(ct.get_last_error())
    return record
