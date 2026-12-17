"""Use one disposable SCM instance to qualify the DECam Windows transport."""

import csv
import ctypes
from ctypes import wintypes
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from time import monotonic, sleep
from uuid import uuid4


HOME = Path(__file__).resolve().parent
SCM = Path("C:/Program Files/DSG-MARS-v12-Signer/service_scm.py")
SCM_SHA = "853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332"
IDENTITY_SHA = "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"
PYTHON_SHA = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
COORDINATOR = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
CANONICAL = {
    "CURRENT.json": "da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json": "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py": "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "original-parent-adapter.cjs": "2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2",
}


def pinned(file, expected):
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"DECAM_SCM_QUAL_PIN:{file.name}")
    return raw


def canonical(row):
    return json.dumps(row, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def publish(file, row):
    temporary = file.with_suffix(".tmp")
    with temporary.open("xb") as stream:
        stream.write(canonical(row))
        stream.flush()
        os.fsync(stream.fileno())
    temporary.rename(file)


def receive(file, seconds=17):
    deadline = monotonic() + seconds
    while monotonic() < deadline:
        try:
            data = file.read_bytes()
        except FileNotFoundError:
            sleep(.07)
            continue
        if not 0 < len(data) <= 8192:
            raise ValueError("DECAM_SCM_QUAL_MESSAGE_SIZE")
        row = json.loads(data)
        if data != canonical(row):
            raise ValueError("DECAM_SCM_QUAL_MESSAGE")
        return row
    raise TimeoutError(f"DECAM_SCM_QUAL_TIMEOUT:{file.name}")


def canonical_readback():
    pins = {}
    for leaf, expected in CANONICAL.items():
        file = COORDINATOR / leaf
        try:
            data = pinned(file, expected)
            pins[leaf] = {"sha256": sha256(data).hexdigest(), "byteLength": len(data)}
        except OSError as exc:
            pins[leaf] = {"winError": exc.winerror, "readable": False}
    try:
        info = (COORDINATOR / "state" / "host.lock").stat()
        lock = {"metadataReadable": True, "byteLength": info.st_size}
    except OSError as exc:
        lock = {"metadataReadable": False, "winError": exc.winerror}
    try:
        (COORDINATOR / "state" / "active.json").stat()
        active = "PRESENT"
    except FileNotFoundError:
        active = "ABSENT"
    except OSError:
        active = "INACCESSIBLE"
    return {"files": pins, "lock": lock, "active": active}


def restricted():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    advapi.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    advapi.IsTokenRestricted.argtypes = [wintypes.HANDLE]
    advapi.IsTokenRestricted.restype = wintypes.BOOL
    token = wintypes.HANDLE()
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), 8, ctypes.byref(token)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return bool(advapi.IsTokenRestricted(token))
    finally:
        kernel.CloseHandle(token)


def user_sid():
    utility = Path(os.environ["SystemRoot"]) / "System32/whoami.exe"
    result = subprocess.run([utility, "/user", "/fo", "csv", "/nh"], stdin=subprocess.DEVNULL,
                            capture_output=True, check=True, timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
    fields = list(csv.reader(result.stdout.decode("oem").splitlines()))
    if len(fields) != 1 or len(fields[0]) != 2 or not re.fullmatch(r"S-1-(?:[0-9]+-)*[0-9]+", fields[0][1]):
        raise ValueError("DECAM_SCM_QUAL_USER_SID")
    return fields[0][1]


def allow_peer_query(sid):
    """Grant a specific peer read-only access to this disposable process object."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    pointer = ctypes.c_void_p

    class Trustee(ctypes.Structure):
        _fields_ = [("multiple", pointer), ("operation", wintypes.DWORD), ("form", wintypes.DWORD),
                    ("type", wintypes.DWORD), ("name", pointer)]

    class Entry(ctypes.Structure):
        _fields_ = [("mask", wintypes.DWORD), ("mode", wintypes.DWORD), ("inherit", wintypes.DWORD),
                    ("trustee", Trustee)]

    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.LocalFree.argtypes = [pointer]
    kernel.LocalFree.restype = pointer
    advapi.ConvertStringSidToSidW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(pointer)]
    advapi.ConvertStringSidToSidW.restype = wintypes.BOOL
    advapi.GetSecurityInfo.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, pointer, pointer,
                                     ctypes.POINTER(pointer), pointer, ctypes.POINTER(pointer)]
    advapi.SetEntriesInAclW.argtypes = [wintypes.ULONG, ctypes.POINTER(Entry), pointer, ctypes.POINTER(pointer)]
    advapi.SetSecurityInfo.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, pointer, pointer, pointer, pointer]
    for symbol in ("GetSecurityInfo", "SetEntriesInAclW", "SetSecurityInfo"):
        getattr(advapi, symbol).restype = wintypes.DWORD

    sid_pointer, old_acl, descriptor, new_acl = (pointer() for _ in range(4))
    own = kernel.GetCurrentProcess()
    try:
        if not advapi.ConvertStringSidToSidW(sid, ctypes.byref(sid_pointer)):
            raise ctypes.WinError(ctypes.get_last_error())
        error = advapi.GetSecurityInfo(own, 6, 4, None, None, ctypes.byref(old_acl), None, ctypes.byref(descriptor))
        if error or not old_acl:
            raise ctypes.WinError(error or 87)
        entry = Entry(0x101000, 1, 0, Trustee(None, 0, 0, 0, sid_pointer))
        error = advapi.SetEntriesInAclW(1, ctypes.byref(entry), old_acl, ctypes.byref(new_acl))
        if error:
            raise ctypes.WinError(error)
        error = advapi.SetSecurityInfo(own, 6, 4, None, None, new_acl, None)
        if error:
            raise ctypes.WinError(error)
    finally:
        for value in (sid_pointer, descriptor, new_acl):
            if value:
                kernel.LocalFree(value)


def work(role, nonce, observer_sid, service):
    sys.path.insert(0, str(HOME))
    from broker_pipe import address, need, serve, transact_client, transact_server

    identity = {"__file__": str(HOME / "identita.py")}
    exec(compile(pinned(HOME / "identita.py", IDENTITY_SHA), "identita.py", "exec"), identity)
    process, image_digest = identity["LiveProcess"], identity["image_digest"]
    service_sid = "S-1-5-80-" + "-".join(map(str, struct.unpack("<5I", sha1(service.upper().encode("utf-16le")).digest())))
    actual_sid = user_sid()
    endpoint = address + "-" + nonce

    def checked(handle, expected, session):
        need(handle.observe() == expected and expected["session"] == session and
             image_digest(Path(expected["exe"])) == PYTHON_SHA, "DECAM_SCM_QUAL_PROCESS")
        return True

    def same_live(handle, expected, pid):
        return pid == expected["pid"] and handle.observe() == expected

    with process(os.getpid()) as me:
        own = me.observe()
        if role == "service":
            need(own["session"] == 0 and restricted() and actual_sid == service_sid, "DECAM_SCM_QUAL_SERVICE_TOKEN")
            before = canonical_readback()
            allow_peer_query(observer_sid)
            publish(HOME / "service" / "identity.json", own)
            peer = receive(HOME / "observer" / "identity.json")
            with process(peer["pid"]) as observer:
                checked(observer, peer, peer["session"])
                need(peer["session"] > 0, "DECAM_SCM_QUAL_OBSERVER_SESSION")
                challenge = canonical({"nonce": nonce, "challenge": uuid4().hex, "pid": own["pid"]})

                def verify(body):
                    return (body == canonical({"challengeSha256": sha256(challenge).hexdigest(), "pid": peer["pid"]})
                            and same_live(observer, peer, peer["pid"]) and same_live(me, own, own["pid"]))

                need(transact_client(endpoint, challenge, expected_server=peer["pid"], verify_reply=verify),
                     "DECAM_SCM_QUAL_ACK")
                need(receive(HOME / "observer" / "confirmed.json") == {"nonce": nonce}, "DECAM_SCM_QUAL_CONFIRMATION")
                after = canonical_readback()
                publish(HOME / "service" / "riscontro.json", {"session": 0, "restricted": True,
                        "serviceSidVerified": True, "observerSession": peer["session"], "kernelPeerPidVerified": True,
                        "responseVerified": True, "scope": "SCM_CANONICAL_R4_READ_ONLY", "sameReadback": before == after,
                        "canonicalReadback": after})
        else:
            need(own["session"] > 0 and actual_sid == observer_sid, "DECAM_SCM_QUAL_OBSERVER_TOKEN")
            allow_peer_query(service_sid)
            peer = receive(HOME / "service" / "identity.json")
            with process(peer["pid"]) as service_handle:
                checked(service_handle, peer, 0)
                with serve(endpoint, observer_sid=observer_sid, service_sid=service_sid) as server:
                    publish(HOME / "observer" / "identity.json", own)

                    def respond(raw, pid):
                        value = json.loads(raw)
                        need(raw == canonical(value) and set(value) == {"nonce", "challenge", "pid"}
                             and value["nonce"] == nonce and re.fullmatch("[a-f0-9]{32}", value["challenge"])
                             and value["pid"] == pid and same_live(service_handle, peer, pid),
                             "DECAM_SCM_QUAL_CHALLENGE")
                        return canonical({"challengeSha256": sha256(raw).hexdigest(), "pid": own["pid"]})

                    transact_server(server, expected_client=lambda pid: same_live(service_handle, peer, pid),
                                    respond=respond, accept_seconds=12, seconds=5)
                publish(HOME / "observer" / "confirmed.json", {"nonce": nonce})


def main(role, nonce, observer_sid):
    service = "DSGDecamR4Qual" + nonce
    if (role not in {"observer", "service"} or not re.fullmatch("[a-f0-9]{32}", nonce)
            or not re.fullmatch(r"S-1-5-21-(?:[0-9]+-){3}[0-9]+", observer_sid)
            or HOME.name != "DSG-DECam-R4-SCM-Qualification-" + nonce
            or HOME.parent != Path(os.environ["ProgramData"])
            or os.environ.get("COMPUTERNAME", "").upper() != "DSG-SHARED"):
        raise ValueError("DECAM_SCM_QUAL_SCOPE")
    if role == "observer":
        work(role, nonce, observer_sid, service)
        return
    scope = {"__file__": str(SCM)}
    exec(compile(pinned(SCM, SCM_SHA), str(SCM), "exec"), scope)
    scope["NAME"] = service

    def prepare():
        def workload(stop):
            try:
                work(role, nonce, observer_sid, service)
            except Exception as exc:
                publish(HOME / "service" / "errore.json", {"errorClass": type(exc).__name__, "detail": str(exc)})
                raise
            finally:
                stop.set()
        return workload

    raise SystemExit(scope["dispatch"](prepare))


if __name__ == "__main__":
    main(*sys.argv[1:])
