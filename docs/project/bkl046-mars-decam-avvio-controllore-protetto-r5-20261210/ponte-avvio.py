"""Request the standard Windows elevation for a single protected controller."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import socket
from subprocess import list2cmdline
import sys


ROOT=Path(__file__).resolve().parent
INSTALL=Path("C:/ProgramData/DSG-DECam-V4/controller-composition-r5")
ENTRY=INSTALL/ROOT.name/"ingresso.py"
PYTHON=Path("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe")
PYTHON_PIN="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
CHANNEL=ROOT/"canale-avvio.py"
CHANNEL_PIN="1c176c988aacc5e52099e2110b3c07a9e679a598fbc479c203e50769088d1bc7"
ENTRY_PIN="4e606bb1816d26e73400f094e88563be3b4a3d1a12a9ecc0665e39d9288a41fa"
LIMIT=184320


class ShellExecuteInfo(ct.Structure):
    _fields_=[
        ("cbSize",w.DWORD),("fMask",w.ULONG),("hwnd",w.HWND),("lpVerb",w.LPCWSTR),
        ("lpFile",w.LPCWSTR),("lpParameters",w.LPCWSTR),("lpDirectory",w.LPCWSTR),("nShow",ct.c_int),
        ("hInstApp",w.HINSTANCE),("lpIDList",ct.c_void_p),("lpClass",w.LPCWSTR),("hkeyClass",w.HKEY),
        ("dwHotKey",w.DWORD),("hMonitor",w.HANDLE),("hProcess",w.HANDLE),
    ]


def load_channel():
    from hashlib import sha256

    raw=CHANNEL.read_bytes()
    if sha256(raw).hexdigest()!=CHANNEL_PIN:
        raise ValueError("DECAM_CONTROLLER_BOOT_PIN")
    module={"__name__":"pinned_boot_channel","__file__":str(CHANNEL)}
    exec(compile(raw,str(CHANNEL),"exec"),module)
    return module


@contextmanager
def request_elevation(nonce, server_pid, server_created):
    shell=ct.WinDLL("shell32",use_last_error=True)
    kernel=ct.WinDLL("kernel32",use_last_error=True)
    launch=shell.ShellExecuteExW
    launch.argtypes=[ct.POINTER(ShellExecuteInfo)]
    launch.restype=w.BOOL
    process_id=kernel.GetProcessId
    process_id.argtypes=[w.HANDLE]
    process_id.restype=w.DWORD
    close=kernel.CloseHandle
    close.argtypes=[w.HANDLE]
    close.restype=w.BOOL
    options=ShellExecuteInfo()
    options.cbSize=ct.sizeof(options)
    options.fMask=0x40|0x100   # NOCLOSEPROCESS | NOASYNC
    options.lpVerb="runas"
    options.lpFile=str(PYTHON)
    options.lpParameters=list2cmdline(["-I","-S","-B",str(ENTRY),nonce,str(server_pid),server_created])
    options.lpDirectory=str(INSTALL)
    options.nShow=0
    if not launch(ct.byref(options)):
        code=ct.get_last_error()
        if code==1223:
            raise ValueError("DECAM_CONTROLLER_BOOT_ELEVATION_CANCELLED")
        raise ct.WinError(code)
    if not options.hProcess:
        raise ValueError("DECAM_CONTROLLER_BOOT_PROCESS_HANDLE")
    try:
        pid=process_id(options.hProcess)
        if pid<=0:
            raise ct.WinError(ct.get_last_error())
        yield pid
    finally:
        close(options.hProcess)


def main(raw):
    if (socket.gethostname().casefold()!="dsg-shared" or ct.windll.shell32.IsUserAnAdmin()
            or Path(sys.executable)!=PYTHON or not 0<len(raw)<=LIMIT):
        raise ValueError("DECAM_CONTROLLER_BOOT_STANDARD_CONTEXT")
    scope=load_channel()
    scope["verified"](PYTHON,PYTHON_PIN)
    scope["verified"](ENTRY,ENTRY_PIN)
    config=json.loads(raw)
    api=scope["channel"]()
    cfg=config.get("launcher",{})
    if cfg.get("pid")!=os.getppid() or api["identity"](cfg["pid"])!=cfg:
        raise ValueError("DECAM_CONTROLLER_BOOT_LAUNCHER")
    return scope["exchange_config"](config,user_sid=config["userSid"],start=request_elevation)


if __name__=="__main__":
    try:
        print(json.dumps({"ready":main(sys.stdin.buffer.read(LIMIT+1))},sort_keys=True))
    except (OSError,ValueError,TypeError,KeyError) as error:
        label=str(error)
        print(label if label.startswith("DECAM_") else "DECAM_CONTROLLER_BOOT_FAILED",file=sys.stderr)
        raise SystemExit(13)
