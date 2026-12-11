"""Commission one DECam V4 key without performing deployment or issuing permits."""

import ctypes
from ctypes import wintypes
from hashlib import file_digest, sha1
import os
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys


ROOT = Path(os.environ["ProgramData"]) / "DSG-DECam-V4"
BIN = Path("C:/Program Files/DSG-MARS-v12-Signer")
PYTHON = BIN / "python/python.exe"
PYTHON_SHA = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
NODE_SHA = "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
SCM_SHA = "853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332"
ROLE_NAMES = {"arb": "DSGDecamV4Arb", "rq": "DSGDecamV4Rq",
              "deployment": "DSGDecamV4Deployment", "operator": "DSGDecamV4Operator"}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify_file(file, expected):
    with file.open("rb") as source:
        need(file_digest(source, "sha256").hexdigest() == expected, "DECAM_COMMISSION_RUNTIME_PIN")


def token_scope():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.ProcessIdToSessionId.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    advapi.IsTokenRestricted.argtypes = [wintypes.HANDLE]
    advapi.IsTokenRestricted.restype = wintypes.BOOL
    advapi.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    session = wintypes.DWORD()
    if not kernel.ProcessIdToSessionId(os.getpid(), ctypes.byref(session)):
        raise ctypes.WinError(ctypes.get_last_error())
    token = wintypes.HANDLE()
    if not advapi.OpenProcessToken(kernel.GetCurrentProcess(), 8, ctypes.byref(token)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return session.value, bool(advapi.IsTokenRestricted(token))
    finally:
        kernel.CloseHandle(token)


def execute(role, sid):
    node = BIN / "node.exe"
    verify_file(node, NODE_SHA)
    result = subprocess.run([node, ROOT / "code/chiave-ruolo.cjs", role, sid, str(PYTHON)],
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=22,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        message = result.stderr.decode("utf-8", "replace")
        known = re.search(r"(?:DECAM_IDENTITY|PJSR_KEY)_[A-Z_]{1,60}", message)
        raise ValueError(known.group() if known else "DECAM_COMMISSION_NODE_FAILED")


def main(role, identity):
    need(Path(__file__).resolve().parent == ROOT / "code"
         and os.environ.get("COMPUTERNAME", "").upper() == "DSG-SHARED"
         and Path(sys.executable) == PYTHON, "DECAM_COMMISSION_HOST")
    verify_file(PYTHON, PYTHON_SHA)
    session, restricted = token_scope()
    if role == "observer":
        need(session > 0 and not restricted and re.fullmatch(r"S-1-5-21-(?:[0-9]+-){3}[0-9]+", identity),
             "DECAM_COMMISSION_OBSERVER_SCOPE")
        execute(role, identity)
        return 0
    need(role in ROLE_NAMES and ROLE_NAMES[role] == identity and session == 0 and restricted,
         "DECAM_COMMISSION_SERVICE_SCOPE")
    sid = "S-1-5-80-" + "-".join(map(str, struct.unpack("<5I", sha1(identity.upper().encode("utf-16le")).digest())))
    service_code = BIN / "service_scm.py"
    verify_file(service_code, SCM_SHA)
    dispatch = runpy.run_path(str(service_code))["dispatch"]
    dispatch.__globals__["NAME"] = identity

    def prepare():
        def enroll(stop):
            try:
                if not stop.is_set():
                    execute(role, sid)
            finally:
                stop.set()
        return enroll

    return dispatch(prepare)


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
