"""Rehearse the launcher read locks against the three original FITS on physical K."""

import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys


ROOT = Path(__file__).resolve().parent
PLAN = ROOT.parent / "BKL046-MARS-DECam-Piano-Differenziale-20261209/piano.json"
PLAN_SHA = "44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a"
TEST = ROOT.parent / "BKL046-MARS-DECam-Custodia-Differenziale-20261209/collaudo.py"
TEST_SHA = "899710239fdd86bc3e7a7adcc2306fd6c85d182d78431f45f35185a191542b0d"
READER = r"""
import ctypes, hashlib, json, os, sys
from ctypes import wintypes
from pathlib import Path
api = ctypes.WinDLL("kernel32", use_last_error=True)
api.CreateFileW.argtypes = [ctypes.c_wchar_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                           wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
api.CreateFileW.restype = ctypes.c_void_p
api.CloseHandle.argtypes = [ctypes.c_void_p]
api.CloseHandle.restype = wintypes.BOOL
session = wintypes.DWORD()
if not api.ProcessIdToSessionId(os.getpid(), ctypes.byref(session)):
    raise ctypes.WinError(ctypes.get_last_error())
rows = []
for name in sys.argv[1:]:
    path = Path(name)
    with path.open("rb") as stream:
        contents = hashlib.file_digest(stream, "sha256").hexdigest()
    handle = api.CreateFileW(str(path), 0x80000000, 0, None, 3, 0, None)
    if handle in (None, ctypes.c_void_p(-1).value):
        exclusive = ctypes.get_last_error()
    else:
        if not api.CloseHandle(handle):
            raise ctypes.WinError(ctypes.get_last_error())
        exclusive = 0
    rows.append({"sha256": contents, "exclusiveReadWin32": exclusive})
print(json.dumps({"session": session.value, "rows": rows}))
"""


def pinned(file, expected):
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Fixed dependency differs: {file.name}")
    return raw


def current_session():
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.ProcessIdToSessionId.argtypes = [wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    api.ProcessIdToSessionId.restype = wintypes.BOOL
    value = wintypes.DWORD()
    if not api.ProcessIdToSessionId(os.getpid(), ctypes.byref(value)):
        raise ctypes.WinError(ctypes.get_last_error())
    return value.value


def observe_reader(paths):
    return json.loads(subprocess.check_output([sys.executable, "-I", "-S", "-B", "-c",
                        READER, *map(str, paths)], timeout=25))


def main(output, runtime, directory):
    if os.environ.get("COMPUTERNAME", "").casefold() != "dsg-shared" or current_session() == 0:
        raise ValueError("Expected the DSG-Shared interactive session")
    plan = json.loads(pinned(PLAN, PLAN_SHA))
    pinned(TEST, TEST_SHA)
    for path, digest in runpy.run_path(str(TEST))["MODULES"].items():
        pinned(runtime / path, digest)
    sys.path.insert(0, str(runtime.resolve(strict=True)))
    sys.path.insert(0, str(TEST.parent))
    from custodia import NativeReadLocks, file_identity

    stages = [plan["stages"][arm] for arm in plan["armOrder"]]
    paths = [directory / row["spfc"]["inputFits"] for row in stages]
    identities = [file_identity(path) for path in paths]
    if len({identity[:2] for identity in identities}) != len(paths):
        raise ValueError("Source identities are not distinct")
    rows = [{"path": path.as_posix(), "sha256": row["spfc"]["inputFitsSha256"], "byteLength": row["fitsBytes"]}
            for path, row in zip(paths, stages, strict=True)]

    def unchanged():
        if list(map(file_identity, paths)) != identities:
            raise ValueError("Pinned file identity drifted")

    locks = NativeReadLocks(rows, guard=unchanged, progress_guard=lambda: None)
    try:
        actual = observe_reader(paths)
        if actual["session"] != current_session():
            raise ValueError("Separate file reader started in a different Windows session")
        for observed, expected in zip(actual["rows"], rows, strict=True):
            if observed["sha256"] != expected["sha256"] or observed["exclusiveReadWin32"] != 32:
                raise ValueError("Simultaneous reads or share enforcement differ")
        locks.verify()
    finally:
        locks.release()
    unchanged()
    after = observe_reader(paths)
    if any(row["exclusiveReadWin32"] != 0 for row in after["rows"]):
        raise ValueError("Exclusive read did not return after release")
    result = {"planSha256": PLAN_SHA, "filesVerified": len(rows),
              "verifiedBytes": sum(row["byteLength"] for row in rows), "interactiveSession": actual["session"],
              "separateProcessSharedReadVerified": True, "exclusiveReadUnderLockWin32": 32,
              "exclusiveReadAfterReleaseWin32": 0, "sourceIdentitiesUnchanged": True,
              "nativeExecutions": 0, "admissionRequested": False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
