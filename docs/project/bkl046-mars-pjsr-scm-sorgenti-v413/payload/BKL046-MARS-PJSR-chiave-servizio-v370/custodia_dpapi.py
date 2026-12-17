"""Protect the broker key under the actual Windows token, with mandatory context."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import re
from socket import gethostname
import sys

kernel=ct.WinDLL("kernel32",use_last_error=True)
security=ct.WinDLL("advapi32",use_last_error=True)
crypto=ct.WinDLL("crypt32",use_last_error=True)
LIMIT=32768
UI_FORBIDDEN=1


class Blob(ct.Structure):
    _fields_=[("size",w.DWORD),("data",ct.c_void_p)]


class SidAndAttributes(ct.Structure):
    _fields_=[("sid",ct.c_void_p),("attributes",w.DWORD)]


for dll,name,args,result in (
    (kernel,"GetCurrentProcess",[],w.HANDLE),
    (kernel,"CloseHandle",[w.HANDLE],w.BOOL),
    (kernel,"LocalFree",[ct.c_void_p],ct.c_void_p),
    (security,"OpenProcessToken",[w.HANDLE,w.DWORD,ct.POINTER(w.HANDLE)],w.BOOL),
    (security,"GetTokenInformation",[w.HANDLE,w.DWORD,ct.c_void_p,w.DWORD,ct.POINTER(w.DWORD)],w.BOOL),
    (security,"ConvertSidToStringSidW",[ct.c_void_p,ct.POINTER(ct.c_void_p)],w.BOOL),
    (crypto,"CryptProtectData",[ct.POINTER(Blob),w.LPCWSTR,ct.POINTER(Blob),
      ct.c_void_p,ct.c_void_p,w.DWORD,ct.POINTER(Blob)],w.BOOL),
    (crypto,"CryptUnprotectData",[ct.POINTER(Blob),ct.c_void_p,ct.POINTER(Blob),
      ct.c_void_p,ct.c_void_p,w.DWORD,ct.POINTER(Blob)],w.BOOL),
):
    call=getattr(dll,name)
    call.argtypes=args
    call.restype=result


def check(ok,error):
    if not ok:
        raise ValueError(error)


def current_sid():
    token=w.HANDLE()
    if not security.OpenProcessToken(kernel.GetCurrentProcess(),8,ct.byref(token)):
        raise ct.WinError(ct.get_last_error())
    try:
        size=w.DWORD()
        security.GetTokenInformation(token,1,None,0,ct.byref(size))
        check(0<size.value<=65536,"PJSR_KEY_TOKEN")
        buffer=ct.create_string_buffer(size.value)
        if not security.GetTokenInformation(token,1,buffer,size,ct.byref(size)):
            raise ct.WinError(ct.get_last_error())
        row=SidAndAttributes.from_buffer(buffer)
        raw=ct.c_void_p()
        if not security.ConvertSidToStringSidW(row.sid,ct.byref(raw)):
            raise ct.WinError(ct.get_last_error())
        try:
            return ct.wstring_at(raw)
        finally:
            kernel.LocalFree(raw)
    finally:
        kernel.CloseHandle(token)


def entropy(expected_sid,key_sha256):
    check(gethostname().upper()=="DSG-SHARED" and current_sid()==expected_sid,"PJSR_KEY_TOKEN")
    check(re.fullmatch("[a-f0-9]{64}",key_sha256),"PJSR_KEY_PUBLIC_PIN")
    return sha256(("BKL046_MARS_PJSR_BROKER_CURRENT_USER_V1|DSG-SHARED|"+expected_sid+"|"+key_sha256).encode()).digest()


def transform(mode,store,used,context):
    check(0<used<=LIMIT and mode in {"PROTECT","UNPROTECT"},"PJSR_KEY_SIZE")
    memory=(ct.c_ubyte*used).from_buffer(store)
    nonce=(ct.c_ubyte*len(context)).from_buffer_copy(context)
    data,pepper,result=Blob(used,ct.addressof(memory)),Blob(len(context),ct.addressof(nonce)),Blob()
    try:
        if mode=="PROTECT":
            ok=crypto.CryptProtectData(ct.byref(data),"DigitalStarGate PJSR broker",ct.byref(pepper),
                                       None,None,UI_FORBIDDEN,ct.byref(result))
        else:
            ok=crypto.CryptUnprotectData(ct.byref(data),None,ct.byref(pepper),None,None,
                                         UI_FORBIDDEN,ct.byref(result))
        check(ok,"PJSR_KEY_DPAPI")
        check(0<result.size<=LIMIT,"PJSR_KEY_RESULT_SIZE")
        output=bytearray(result.size)
        dest=(ct.c_ubyte*result.size).from_buffer(output)
        ct.memmove(dest,result.data,result.size)
        return output
    finally:
        ct.memset(memory,0,used)
        if result.data:
            if result.size:
                ct.memset(result.data,0,result.size)
            kernel.LocalFree(result.data)


def main():
    mode,sid,pin=sys.argv[1:]
    context=entropy(sid,pin)
    buffer=bytearray(LIMIT+1)
    output=None
    try:
        used=sys.stdin.buffer.readinto(buffer)
        output=transform(mode,buffer,used,context)
        sys.stdout.buffer.write(output)
        sys.stdout.buffer.flush()
    finally:
        buffer[:]=b"\0"*len(buffer)
        if output is not None:
            output[:]=b"\0"*len(output)


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError) as exc:
        # Never log buffers or any key material.
        message=str(exc) if isinstance(exc,ValueError) else "PJSR_KEY_WINDOWS_ERROR"
        print(message,file=sys.stderr)
        raise SystemExit(13) from None
