"""Witness the exit on the original Win32 handle opened before the close request."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import sys

source=Path("O:/BKL046-MARS-roundtrip-padre-figlio-v1/identita.py")
raw=source.read_bytes()
assert sha256(raw).hexdigest()=="3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"
module={}
exec(compile(raw,str(source),"exec"),module)
expected=json.loads(sys.argv[1])
user32=ct.WinDLL("user32",use_last_error=True)
user32.GetWindowThreadProcessId.argtypes=[w.HWND,ct.POINTER(w.DWORD)]
user32.GetWindowThreadProcessId.restype=w.DWORD
user32.IsWindowVisible.argtypes=[w.HWND]
user32.IsWindowVisible.restype=w.BOOL
user32.IsWindow.argtypes=[w.HWND]
user32.IsWindow.restype=w.BOOL
window_pid=w.DWORD()

with module["LiveProcess"](expected["pid"]) as original:
    before=original.observe()
    assert user32.GetWindowThreadProcessId(expected["hwnd"],ct.byref(window_pid))
    assert user32.IsWindowVisible(expected["hwnd"]) and window_pid.value==expected["pid"]
    assert before["creationFiletime"]==expected["creationFiletime"] and before["session"]==expected["session"]
    assert module["image_digest"](Path(before["exe"]))==expected["imageSha256"]
    assert original.observe()==before
    print(json.dumps({"status":"BOUND","pid":before["pid"]}),flush=True)
    assert original.api.WaitForSingleObject(original.handle,18000)==0
    clocks=[w.FILETIME() for _ in range(4)]
    end_code=w.DWORD()
    original.api.GetExitCodeProcess.argtypes=[w.HANDLE,ct.POINTER(w.DWORD)]
    original.api.GetExitCodeProcess.restype=w.BOOL
    assert original.api.GetProcessTimes(original.handle,*(ct.byref(f) for f in clocks))
    assert original.api.GetExitCodeProcess(original.handle,ct.byref(end_code))
    birth,end=[(clock.dwHighDateTime<<32)|clock.dwLowDateTime for clock in clocks[:2]]
    assert str(birth)==before["creationFiletime"] and end>birth
    print(json.dumps(dict(status="EXIT",pid=before["pid"],creationFiletime=str(birth),exitCode=end_code.value,
                          windowGone=not user32.IsWindow(expected["hwnd"]),originalHandleVerified=True)),flush=True)
