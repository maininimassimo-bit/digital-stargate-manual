"""Transfer controller configuration and readiness through a local process-bound pipe."""
from contextlib import contextmanager
import ctypes as ct
from hashlib import sha256
import os
from pathlib import Path
import re
from time import monotonic


ROOT = Path(__file__).resolve().parent
CHANNEL = ROOT.parent/"BKL046-MARS-DECam-Canale-Controllore-R5-20261210/canale.py"
PIN = "c131c43ff202f258da7837009c6a6ef9ff7086a64ad2a39143a0106e7afc1c7f"
PREFIX = r"\\.\pipe\DSG-MARS-DECAM-Controller-Boot-R5"
LIMIT = 184320


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def verified(path, expected):
    need(path.resolve(strict=True) == path and path.is_file() and path.stat().st_nlink == 1,
         "DECAM_CONTROLLER_BOOT_PATH")
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == expected, "DECAM_CONTROLLER_BOOT_PIN")
    return raw


def channel():
    scope = {"__name__":"pinned_controller_boot_channel","__file__":str(CHANNEL)}
    exec(compile(verified(CHANNEL,PIN),str(CHANNEL),"exec"),scope)
    return scope


def protocol():
    api=channel()
    pipe=api["io"]()
    pipe.update(address=PREFIX,limit=LIMIT)
    # Use the same Win32 transport, with a separate address and a larger configuration frame.
    api["LIMIT"]=LIMIT
    return api,pipe


def address(nonce,fixture):
    need(type(nonce) is str and re.fullmatch(r"[a-f0-9]{32}",nonce), "DECAM_CONTROLLER_BOOT_NONCE")
    return PREFIX+("-fixture-" if fixture else "-")+nonce


def exchange_config(config, *, user_sid, start, fixture=False, wait=12):
    api,pipe=protocol()
    nonce=config["nonce"]
    name=address(nonce,fixture)
    wire=api["encode"](config)
    need(0<len(wire)<=LIMIT,"DECAM_CONTROLLER_BOOT_LENGTH")
    server=api["identity"](os.getpid())
    with api["endpoint"](pipe,name,user_sid,fixture) as handle:
        with start(nonce,server["pid"],server["creationFiletime"]) as expected_pid:
            connect=pipe["win"].ConnectNamedPipe(handle,overlapped=True)
            _,error=pipe["complete"](connect,pipe["seconds_left"](monotonic()+wait))
            need(error in (0,535),"DECAM_CONTROLLER_BOOT_CONNECT")
            end=monotonic()+8
            pipe["assert_peer"](handle,True,expected_pid)
            child=api["identity"](expected_pid)
            api["check_context"](nonce,child,server)
            hello=api["packet"](pipe["read"](handle,end),{"nonce","child"})
            need(hello=={"nonce":nonce,"child":child},"DECAM_CONTROLLER_BOOT_CHILD")
            pipe["assert_peer"](handle,True,expected_pid)
            pipe["write"](handle,wire,end)
            ready=api["packet"](pipe["read"](handle,end),{"nonce","controller","configSha256"})
            pipe["assert_peer"](handle,True,expected_pid)
            need(ready=={"nonce":nonce,"controller":child,"configSha256":sha256(wire).hexdigest()}
                 and api["identity"](expected_pid)==child,"DECAM_CONTROLLER_BOOT_READY")
            pipe["write"](handle,b"READY",end)
            return child


@contextmanager
def accept_config(nonce, server_pid, server_created, *, fixture=False):
    api,pipe=protocol()
    name=address(nonce,fixture)
    server=api["identity"](server_pid)
    child=api["identity"](os.getpid())
    api["check_context"](nonce,child,server)
    need(server["creationFiletime"]==server_created,"DECAM_CONTROLLER_BOOT_SERVER")
    handle=pipe["kernel"].CreateFileW(name,0x100083,0,None,3,0x40110000,None)
    if handle==pipe["INVALID_HANDLE"]:
        raise ct.WinError(ct.get_last_error())
    try:
        end=monotonic()+8
        pipe["assert_peer"](handle,False,server_pid)
        pipe["write"](handle,api["encode"]({"nonce":nonce,"child":child}),end)
        raw=pipe["read"](handle,end)
        pipe["assert_peer"](handle,False,server_pid)
        need(api["identity"](server_pid)==server,"DECAM_CONTROLLER_BOOT_SERVER")
        used=False

        def ready(facts):
            nonlocal used
            need(not used and facts==child and api["identity"](server_pid)==server,
                 "DECAM_CONTROLLER_BOOT_READY")
            used=True
            pipe["assert_peer"](handle,False,server_pid)
            pipe["write"](handle,api["encode"]({"nonce":nonce,"controller":child,
                "configSha256":sha256(raw).hexdigest()}),end)
            need(pipe["read"](handle,end)==b"READY","DECAM_CONTROLLER_BOOT_ACK")

        yield raw,ready
    finally:
        pipe["win"].CloseHandle(handle)
