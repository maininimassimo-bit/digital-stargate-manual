"""Attest a watched child by handle across the ordinary window close."""

import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "BKL046-MARS-DECam-chiusura-custodita-20261203/finestra-prova.py"
PROBE_SHA = "4b9b7a63b911c54d14f673bfb28849bd1aeebbb393984d2c3e2f3d71a0dbeca2"
sys.path.insert(0,str(ROOT/"BKL046-MARS-DECam-R4-Firmato-Differenziale-20261209"))
from osserva import r4


def main(ticket):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)]*4
    kernel.GetProcessTimes.restype = wintypes.BOOL
    kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE,wintypes.DWORD]
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
    kernel.GetExitCodeProcess.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    vanished = ctypes.WinDLL("user32", use_last_error=True).IsWindow
    vanished.argtypes, vanished.restype = [wintypes.HWND], wintypes.BOOL
    handle = kernel.OpenProcess(0x101000, False, ticket["pid"])
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        def times():
            stamps = [wintypes.FILETIME() for _ in range(4)]
            assert kernel.GetProcessTimes(handle, *(ctypes.byref(stamp) for stamp in stamps))
            return [str(stamp.dwHighDateTime << 32 | stamp.dwLowDateTime) for stamp in stamps[:2]]

        assert times()[0] == ticket["creationFiletime"] and kernel.WaitForSingleObject(handle,0)==258
        assert r4.toolhelp()[ticket["pid"]][1] == ticket["originalParentPid"]
        assert sha256(PROBE.read_bytes()).hexdigest() == PROBE_SHA
        subprocess.run([sys.executable,"-I","-S","-B",str(PROBE),json.dumps(ticket)],
                       timeout=5,check=True,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
        assert kernel.WaitForSingleObject(handle,0)==258
        identity = {key:ticket[key] for key in ("pid","hwnd","session","creationFiletime")}
        print(json.dumps(dict(identity,status="HELD")),flush=True)
        assert kernel.WaitForSingleObject(handle,22000)==0
        result = wintypes.DWORD()
        assert kernel.GetExitCodeProcess(handle,ctypes.byref(result))
        birth, end = times()
        assert birth == ticket["creationFiletime"] and int(end)>int(birth)
        print(json.dumps(dict(identity,status="EXIT",originalHandleVerified=True,
                              exitCode=result.value,windowGone=not vanished(ticket["hwnd"]),
                              exitFiletime=end)),flush=True)
    finally:
        kernel.CloseHandle(handle)


if __name__ == "__main__":
    main(json.loads(sys.stdin.buffer.readline(4097)))
