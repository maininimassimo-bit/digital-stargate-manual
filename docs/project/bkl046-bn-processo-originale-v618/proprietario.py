"""Build the native command and track exit on the original owned Win32 handle."""
import ctypes
from ctypes import wintypes
from hashlib import file_digest, sha256
import os
from pathlib import Path
import subprocess
from types import ModuleType

PI = Path(r"C:\Program Files\PixInsight\bin\PixInsight.exe")
PI_SHA = "76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
OBS_SHA = "7716189c5c9d59af1338ea76454f8f4090759fee799d7ba0cb8543f0a1ab0df3"

def require(test, name):
    if not test:
        raise ValueError(name)

def file_sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

def native_command(entry, source_sha):
    require(entry.is_absolute() and entry.name=="capture-entry.js" and "," not in str(entry),
            "UNEXPECTED_PJSR_ENTRY")
    require(file_sha(entry)==source_sha,"PJSR_ENTRY_CHANGED")
    require(file_sha(PI)==PI_SHA,"PIXINSIGHT_BINARY_CHANGED")
    return [str(PI),"-n","--automation-mode","--no-startup-scripts",
            "--no-startup-check-updates","-r="+str(entry)]

def win32_observer(path):
    raw=Path(path).read_bytes()
    require(sha256(raw).hexdigest()==OBS_SHA,"WIN32_OBSERVER_PIN_MISMATCH")
    module=ModuleType("win32_observer")
    exec(compile(raw,"win32_observer","exec"),module.__dict__)
    return module

def image_path(handle, kernel):
    query=kernel.QueryFullProcessImageNameW
    query.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)]
    query.restype=wintypes.BOOL
    path=ctypes.create_unicode_buffer(32768)
    length=wintypes.DWORD(len(path))
    if not query(handle,0,path,ctypes.byref(length)):
        raise ctypes.WinError(ctypes.get_last_error())
    return Path(path.value)

class Owned:
    """The creator keeps the Popen object. No PID reopen, termination or adoption."""
    def __init__(self, process, expected_image, expected_sha, observer):
        self._process=process
        self._original=observer.OriginalProcess(process)
        seen=image_path(self._original.handle,observer.kernel)
        require(os.path.normcase(str(seen))==os.path.normcase(str(expected_image))
                and file_sha(seen)==expected_sha and not self._original.signaled(),
                "ORIGINAL_IMAGE_OR_LIFETIME_MISMATCH")
        self._identity={"pid":process.pid,"creationFiletime":str(self._original.creation),
                        "imageSha256":expected_sha,"parentPid":os.getpid()}

    def identity(self):
        return dict(self._identity)

    def await_exit(self, timeout):
        try:
            code=self._process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            return None
        observed=self._original.exit(self._identity["pid"],self._identity["creationFiletime"])
        require(observed["exitCode"]==code,"ORIGINAL_EXIT_RESULT_MISMATCH")
        return {**self._identity,**observed}
