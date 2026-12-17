"""Bind a child Win32 station/desktop readback to a detached process launch."""
from hashlib import sha256
import json
from pathlib import Path
import secrets


STDIO = Path("O:/BKL046-R18-R2-Diagnosi-Sottosistema-Windows-20261209/stdio.py")
STDIO_SHA = "0396848dfd4f819492ca8f475061e715dc3e75609a6dfaf70e3b19ed89aa4084"

PAYLOAD = r"""
import json
import os

print(json.dumps(dict(stage="interpreter", pid=os.getpid(), challenge=CHALLENGE), ensure_ascii=True), flush=True)

import ctypes as c
from ctypes import wintypes as w

def bind(dll, name, result, *args):
    method = getattr(dll, name)
    method.restype = result
    method.argtypes = args
    return method

kernel = c.WinDLL("kernel32", use_last_error=True, winmode=0x800)
user = c.WinDLL("user32", use_last_error=True, winmode=0x800)
get_station = bind(user, "GetProcessWindowStation", w.HANDLE)
get_desktop = bind(user, "GetThreadDesktop", w.HANDLE, w.DWORD)
tid = bind(kernel, "GetCurrentThreadId", w.DWORD)()
get_info = bind(user, "GetUserObjectInformationW", w.BOOL, w.HANDLE, c.c_int, c.c_void_p,
                w.DWORD, c.POINTER(w.DWORD))
session = w.DWORD()
if not bind(kernel, "ProcessIdToSessionId", w.BOOL, w.DWORD, c.POINTER(w.DWORD))(os.getpid(), c.byref(session)):
    raise c.WinError(c.get_last_error())

def info(handle, index, buffer):
    if not handle:
        raise c.WinError(c.get_last_error())
    length = w.DWORD()
    if not get_info(handle, index, c.byref(buffer), c.sizeof(buffer), c.byref(length)):
        raise c.WinError(c.get_last_error())
    return buffer.value

desktop = get_desktop(tid)
record = dict(stage="userObjects", pid=os.getpid(), challenge=CHALLENGE, session=session.value,
              station=info(get_station(), 2, c.create_unicode_buffer(256)),
              desktop=info(desktop, 2, c.create_unicode_buffer(256)),
              receivesInput=bool(info(desktop, 6, w.BOOL())))
print(json.dumps(record, ensure_ascii=True, sort_keys=True), flush=True)
libraries = {}
for library in ("gdi32.dll", "ole32.dll"):
    try:
        c.WinDLL(library, use_last_error=True, winmode=0x800)
    except OSError as error:
        libraries[library] = error.winerror if error.winerror is not None else -1
    else:
        libraries[library] = 0
print(json.dumps(dict(stage="nativeLibraries", pid=os.getpid(), challenge=CHALLENGE, results=libraries),
                 ensure_ascii=True, sort_keys=True), flush=True)
raise SystemExit(37)
"""


class SynchronousCreationRefusal(RuntimeError):
    """CreateProcessAsUserW failed without returning a child process."""

    def __init__(self, winerror):
        self.winerror = winerror
        super().__init__(f"CreateProcessAsUserW declined with Win32 {winerror}")


def load_stdio():
    raw = STDIO.read_bytes()
    if sha256(raw).hexdigest() != STDIO_SHA:
        raise ValueError("Frozen stdio source differs")
    text = raw.decode().split("\ndef main(output):", 1)[0]
    replacements = {
        "def run_python(scope, token, names, exe, expression, work, case_dir):":
            "def run_python(scope, token, names, exe, expression, work, case_dir, desktop):",
        "            start.base.flags = 0x100":
            "            start.base.flags = 0x100\n            start.base.desktop = desktop",

        "                    must(create(token, str(exe), cmd, None, None, True, flags, None, str(work), ct.byref(start), ct.byref(process)))":
            "                    ct.set_last_error(0)\n"
            "                    if not create(token, str(exe), cmd, None, None, True, flags, None, str(work), ct.byref(start), ct.byref(process)):\n"
            "                        winerror = ct.get_last_error()\n"
            "                        if process.process or process.thread or process.pid or process.tid or not winerror:\n"
            "                            raise RuntimeError('Creation failed with uncertain child state')\n"
            "                        raise SynchronousCreationRefusal(winerror)",
        "    return dict(exitCode=int(result.value), marker=":
            "    return dict(exitCode=int(result.value), childPid=int(process.pid), marker=",
    }
    for old, new in replacements.items():
        if text.count(old) != 1:
            raise ValueError("Frozen stdio boundary differs")
        text = text.replace(old, new)
    scope = dict(__file__=str(STDIO), __name__="station_attestation_stdio",
                 SynchronousCreationRefusal=SynchronousCreationRefusal)
    exec(compile(text, str(STDIO), "exec"), scope)
    return scope["run_python"]


def verify_identity(record, challenge, pid, session, station, desktop):
    return record == dict(stage="userObjects", pid=pid, challenge=challenge, session=session,
                          station=station, desktop=desktop, receivesInput=False)


def attest(run_python, scope, token, sids, exe, work, case_dir, session, station, desktop, allow_preinterpreter_denial=False):
    challenge = secrets.token_hex(16)
    expression = "CHALLENGE = " + repr(challenge) + "\n" + PAYLOAD
    outcome = run_python(scope, token, sids, exe, expression, work, case_dir, station + "\\" + desktop)
    pid = outcome.pop("childPid")
    records = [json.loads(line) for line in outcome.pop("marker").splitlines()]
    early = dict(stage="interpreter", pid=pid, challenge=challenge)
    if (allow_preinterpreter_denial and not records and outcome["restrictedListVerified"]
            and outcome["exitCode"] in (0xC0000022, 0xC0000142)):
        return dict(**outcome, interpreterVerified=False, userObjectsVerified=False)
    if not records or records[0] != early or not outcome["restrictedListVerified"]:
        raise ValueError("The exact launched child did not attest interpreter startup")
    if len(records) == 1 and outcome["exitCode"] == 1:
        return dict(**outcome, interpreterVerified=True, userObjectsVerified=False)
    if len(records) != 3 or outcome["exitCode"] != 37:
        raise ValueError("Unexpected user-object attestation protocol")
    record = records[1]
    if not verify_identity(record, challenge, pid, session, station, desktop):
        raise ValueError("The actual child station/desktop or identity differs from the request")
    libraries = records[2]
    values = libraries.get("results")
    if (not isinstance(values, dict) or set(values) != {"gdi32.dll", "ole32.dll"}
            or any(type(code) is not int for code in values.values())
            or libraries != dict(stage="nativeLibraries", pid=pid, challenge=challenge, results=values)):
        raise ValueError("Malformed same-child library response")
    negative = {
        "pid": (challenge, pid + 1, session, station, desktop),
        "nonce": ("x" + challenge, pid, session, station, desktop),
        "session": (challenge, pid, session + 1, station, desktop),
        "station": (challenge, pid, session, station + "Other", desktop),
        "desktop": (challenge, pid, session, station, desktop + "Other"),
    }
    if any(verify_identity(record, *parameters) for parameters in negative.values()):
        raise ValueError("A mismatched child context was accepted")
    return dict(**outcome, interpreterVerified=True, userObjectsVerified=True,
                activeInputDesktop=False, nativeLibraries=values, mismatchesRejected=sorted(negative))
