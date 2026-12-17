"""Verify Windows and Qt scratch operations on the physical K work share."""

import ctypes
from ctypes import wintypes
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


QT_RUNTIME = r"C:\Program Files\DSG-MARS-UI-v11\qt-runtime"
QFILE = r"""
import ctypes, hashlib, json, os, sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from PySide6.QtCore import QCoreApplication, QFile, QIODevice
app=QCoreApplication([])
api=ctypes.WinDLL("kernel32",use_last_error=True)
tmp=ctypes.create_unicode_buffer(32768)
length=api.GetTempPathW(len(tmp),tmp)
if not 0<length<len(tmp): raise ctypes.WinError(ctypes.get_last_error())
root=Path(tmp.value)
if root!=Path(sys.argv[2]): raise ValueError("Child is not using bound scratch")
target=root/"fixture-writing.xisf"
out=QFile(str(target))
flags=QIODevice.OpenModeFlag.WriteOnly|QIODevice.OpenModeFlag.NewOnly
if not out.open(flags): raise OSError(out.errorString())
block=hashlib.shake_256(b"BKL046 scratch fixture").digest(1024*1024)
digest=hashlib.sha256()
for _ in range(80):
    if out.write(block)!=len(block): raise OSError(out.errorString())
    digest.update(block)
if not out.flush(): raise OSError(out.errorString())
out.close()
print(json.dumps({"bytesWritten":len(block)*80,"sha256":digest.hexdigest(),"windowsTempBound":True}))
"""


def available(path):
    api = ctypes.WinDLL("kernel32", use_last_error=True)
    call = api.GetDiskFreeSpaceExW
    pointer = ctypes.POINTER(ctypes.c_ulonglong)
    call.argtypes = [wintypes.LPCWSTR, pointer, pointer, pointer]
    call.restype = wintypes.BOOL
    count = ctypes.c_ulonglong()
    if not call(str(path), ctypes.byref(count), None, None):
        raise ctypes.WinError(ctypes.get_last_error())
    return count.value


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def main(output, designated):
    if os.environ.get("COMPUTERNAME", "").casefold() != "dsg-shared":
        raise ValueError("Expected DSG-Shared")
    expected = Path(r"\\172.30.246.1\DSG-K-Work$\BKL046-archivi-scientifici")
    if designated != expected or not designated.is_dir():
        raise ValueError("Scratch root differs from the designated K archive subdirectory")
    host_available = available(designated)
    if host_available < 80*1024**2:
        raise ValueError("Insufficient bytes for the write fixture")
    with TemporaryDirectory(prefix="decam-scratch-fixture-", dir=designated) as work:
        root = Path(work)
        env = dict(os.environ, TEMP=work, TMP=work)
        child = json.loads(subprocess.check_output([sys.executable, "-I", "-S", "-B", "-c",
                                                    QFILE, QT_RUNTIME, work], env=env, timeout=45))
        written = root / "fixture-writing.xisf"
        with written.open("r+b") as stream:
            os.fsync(stream.fileno())
        before = written.stat()
        if before.st_size != child["bytesWritten"] or digest(written) != child["sha256"]:
            raise ValueError("Qt bytes differ on reopen")
        committed = root / "fixture-complete.xisf"
        os.link(written, committed)
        try:
            os.link(written, committed)
        except FileExistsError:
            collision_blocked = True
        else:
            raise ValueError("Existing output was replaced")
        written.unlink()
        after = committed.stat()
        if (before.st_dev, before.st_ino, before.st_size) != (after.st_dev, after.st_ino, after.st_size):
            raise ValueError("Atomic publication changed file identity")
        if digest(committed) != child["sha256"] or written.exists():
            raise ValueError("Published fixture differs")
    report = {"qtBytesWrittenAndReadBack": child["bytesWritten"], "sha256": child["sha256"],
              "windowsTempBound": child["windowsTempBound"], "collisionBlocked": collision_blocked,
              "publicationKeptFileIdentity": True, "fixtureDirectoryRemoved": not root.exists(),
              "availableBytesBefore": host_available, "nativeExecutions": 0}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
