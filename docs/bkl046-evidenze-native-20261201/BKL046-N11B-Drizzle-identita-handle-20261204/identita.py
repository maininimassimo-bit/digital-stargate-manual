"""Produce N11B identity and exit facts from the caller-owned Popen."""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes as w
from hashlib import file_digest
import msvcrt
import os
from pathlib import Path
import runpy
import stat


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
NATIVE = Path("C:/Program Files/PixInsight/bin/PixInsight.exe")
NATIVE_SHA = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
HELPERS = (
    (Path("O:/BKL046-Drizzle-catena-supervisore-v1/native_identity.py"),
     "fe483b726bf092f9b809bb9a8cc000ac253dbcb3e28560c8643d0029c4bfcc97"),
    (BASE/"BKL046-MARS-v12-custodia-testimone-20261204"/"custodia.py",
     "f9d17462e6ed31c52886a9dac7415b2f4a1fd1eac551a3f80b966cbdd6d85664"),
)


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def checked_module(path,pin):
    from hashlib import sha256
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==pin,"N11B_IDENTITY_CODE_PIN")
    return runpy.run_path(str(path))


def handle_image(kernel,handle):
    query=kernel.QueryFullProcessImageNameW
    query.argtypes=[w.HANDLE,w.DWORD,w.LPWSTR,ctypes.POINTER(w.DWORD)]
    query.restype=w.BOOL
    text=ctypes.create_unicode_buffer(32768)
    length=w.DWORD(len(text))
    if not query(handle,0,text,ctypes.byref(length)):
        raise ctypes.WinError(ctypes.get_last_error())
    need(length.value==len(text.value),"N11B_IDENTITY_IMAGE_LENGTH")
    return Path(text.value)


def token_session(kernel,handle):
    security=ctypes.WinDLL("advapi32",use_last_error=True)
    security.OpenProcessToken.argtypes=[w.HANDLE,w.DWORD,ctypes.POINTER(w.HANDLE)]
    security.OpenProcessToken.restype=w.BOOL
    security.GetTokenInformation.argtypes=[w.HANDLE,ctypes.c_int,ctypes.c_void_p,w.DWORD,ctypes.POINTER(w.DWORD)]
    security.GetTokenInformation.restype=w.BOOL
    token=w.HANDLE()
    if not security.OpenProcessToken(handle,0x0008,ctypes.byref(token)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        session,length=w.DWORD(),w.DWORD()
        if not security.GetTokenInformation(token,12,ctypes.byref(session),ctypes.sizeof(session),ctypes.byref(length)):
            raise ctypes.WinError(ctypes.get_last_error())
        need(length.value==ctypes.sizeof(session),"N11B_IDENTITY_SESSION_LENGTH")
        return int(session.value)
    finally:
        if not kernel.CloseHandle(token):
            raise ctypes.WinError(ctypes.get_last_error())


@contextmanager
def _bind(owner, expected_exe, expected_sha, expected_session, *, native):
    need(type(expected_session) is int and 0<expected_session<2**32,"N11B_IDENTITY_EXPECTED_SESSION")
    process,custody=(checked_module(*item) for item in HELPERS)
    witness=process["OriginalHandleWitness"](owner)
    kernel=process["_api"]()
    kernel.CloseHandle.argtypes=[w.HANDLE]
    kernel.CloseHandle.restype=w.BOOL
    handle=witness._handle
    image=handle_image(kernel,handle)
    need(image==expected_exe,"N11B_IDENTITY_IMAGE")
    session=token_session(kernel,handle)
    need(session==expected_session,"N11B_IDENTITY_SESSION")
    fs=custody["kernel"]()
    image_handle=custody["open_path"](fs,image,custody["GENERIC_READ"],custody["FILE_FLAG_OPEN_REPARSE_POINT"])
    try:
        fd=msvcrt.open_osfhandle(image_handle,os.O_RDONLY|os.O_BINARY)
    except BaseException:
        fs.CloseHandle(image_handle)
        raise
    with os.fdopen(fd,"rb") as stream:
        props=os.fstat(stream.fileno())
        need(stat.S_ISREG(props.st_mode) and not props.st_file_attributes&custody["REPARSE"],
             "N11B_IDENTITY_IMAGE_OBJECT")
        image_sha=file_digest(stream,"sha256").hexdigest()
        need(image_sha==expected_sha,"N11B_IDENTITY_IMAGE_PIN")
        need(witness._facts()["exited"] is False,"N11B_IDENTITY_EXIT_DURING_BIND")

        def observe():
            need(not stream.closed,"N11B_IDENTITY_CUSTODY_ENDED")
            facts=witness._facts()
            popen=witness._child.poll()
            if facts["exited"]:
                need(popen==facts["exitCode"],"N11B_IDENTITY_EXIT_DISAGREES")
                state="ORIGINAL_HANDLE_EXIT_OBSERVED"
            else:
                need(popen is None and handle_image(kernel,handle)==image and
                     token_session(kernel,handle)==session and witness._facts()==facts,
                     "N11B_IDENTITY_RUNNING_CHANGED")
                state="ORIGINAL_HANDLE_RUNNING"
            return dict(schema="BKL046_ORIGINAL_POPEN_HANDLE_IDENTITY_EXIT_FACTS_V1",
                        state=state,session=session,imageSha256=image_sha,pid=facts["pid"],
                        creationFiletime=facts["creationFiletime"],sameOriginalPopenAndHandle=True,
                        nativeProfileIdentityObserved=native,originalHandleClosedByCollector=False,
                        processSignalsSent=0,freshPidQueriesAfterPin=0,popenExitAfter=popen,
                        originalHandleExitCode=facts["exitCode"] if facts["exited"] else 259,
                        originalHandleExitFiletime=facts["exitFiletime"] if facts["exited"] else "0")

        yield observe


def native_binding(owner, session):
    return _bind(owner,NATIVE,NATIVE_SHA,session,native=True)