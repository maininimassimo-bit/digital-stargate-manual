"""Reclaim NTFS space in the recorded BKL-046 research replicas without changing their bytes."""
import ctypes as ct
from ctypes import wintypes as w
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import zipfile

BASE = Path("O:/BKL046-IA-versioni-v18-v20-replica-v1")
V602 = Path("O:/BKL046-rilettura-v602-da-H")
WHAM = Path("O:/BKL046-IC1805-WHAM-fasci-disgiunti-v1")
RECORD = "Registro-requisiti-v602.proposto.json"
CUSTODY_HASH = "2758baba22c7dbef6d44cfd6c293a065e1fbb883e7328b086f4063d8e0e47aa1"


def need(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def identity(path):
    row = path.stat(follow_symlinks=False)
    excluded = stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_OFFLINE | stat.FILE_ATTRIBUTE_ENCRYPTED
    need(path.resolve(strict=True) == path and stat.S_ISREG(row.st_mode) and
         not row.st_file_attributes & excluded and row.st_nlink == 1, str(path))
    return row.st_dev, row.st_ino, row.st_size, row.st_mtime_ns


def allocate_bytes(path):
    api = ct.WinDLL("kernel32", use_last_error=True).GetCompressedFileSizeW
    api.argtypes = [w.LPCWSTR, ct.POINTER(w.DWORD)]
    api.restype = w.DWORD
    high = w.DWORD()
    ct.set_last_error(0)
    low = api(str(path), ct.byref(high))
    if low == 0xffffffff and ct.get_last_error():
        raise ct.WinError(ct.get_last_error())
    return (high.value << 32) + low


def validated_replicas():
    semantic = Path("O:/BKL046-conoscenza-semantica-v602")
    original_v601 = Path("O:/BKL046-ProcessInstance-staging-v601")
    v601_file = "Registro-requisiti-chiusura-v46.json"
    criteria = "Matrice-lacune-v602.proposta.json"
    for target, counterpart in (
        (semantic / "replay-v602" / RECORD, semantic / "candidata" / RECORD),
        (semantic / "replay-v602" / criteria, V602 / criteria),
        (V602 / "replay" / criteria, V602 / criteria),
        (V602 / "v601" / v601_file, original_v601 / "fixture-processinstance-v601" / v601_file),
        (original_v601 / "replay" / original_v601.name / "fixture-processinstance-v601" / v601_file,
         original_v601 / "fixture-processinstance-v601" / v601_file),
    ):
        yield target, digest(counterpart), "matching-original"


def main():
    need(os.environ["COMPUTERNAME"].upper() == "DSG-SHARED", "VM_REQUIRED")
    result = Path(sys.argv[1])
    refs = []
    for path, want, reference in validated_replicas():
        before_identity = identity(path)
        need(digest(path) == want and identity(path) == before_identity, "ORIGINAL_CONTENT_DRIFT")
        refs.append((path, want, reference, before_identity))
    start = shutil.disk_usage("O:\\").free
    rows = []
    compact = Path(os.environ["SystemRoot"]) / "System32" / "compact.exe"
    with result.open("x", encoding="utf-8") as report:
        for path, want, reference, before_identity in refs:
            need(identity(path) == before_identity and digest(path) == want, "REPLICA_DRIFT")
            older = allocate_bytes(path)
            run = subprocess.run([str(compact), "/C", "/Q", str(path)], cwd=str(path.parent),
                                 stdin=subprocess.DEVNULL, capture_output=True, timeout=150)
            need(run.returncode == 0, f"COMPACT_EXIT_{run.returncode}:{path}")
            need(path.stat(follow_symlinks=False).st_file_attributes & stat.FILE_ATTRIBUTE_COMPRESSED and
                 identity(path) == before_identity and digest(path) == want, "COMPRESSED_CONTENT_DRIFT")
            rows.append(dict(path=str(path), sha256=want, verifiedAgainst=reference,
                             logicalBytes=before_identity[2], allocatedBefore=older,
                             allocatedAfter=allocate_bytes(path)))
        final = dict(schema="BKL046_STORAGE_REPLICA_COMPRESSION_V1", host="DSG-SHARED", volume="O:",
                     freeBefore=start, freeAfter=shutil.disk_usage("O:\\").free, files=rows,
                     canonicalRegistryAccessed=False, publisherAccessed=False, pixInsightStarted=False)
        json.dump(final, report, indent=2)
        report.write("\n")
    print(json.dumps({key: value for key, value in final.items() if key != "files"}))


if __name__ == "__main__":
    main()