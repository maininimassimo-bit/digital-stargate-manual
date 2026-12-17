"""Reclaim space by compressing byte-matched historical replicas in place."""
import ctypes
from ctypes import wintypes
from hashlib import file_digest
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

BASE=Path("O:/")
REPLICAS={
    "BKL046-WFC3-EE-ammassi-v1":"replica-da-H",
    "BKL046-ACS-CTE-47Tuc-visita06-v1":"replay-H",
    "BKL046-ACS-17979-registrazione-visite-v1":"replay-H",
    "BKL046-ACS-17979-gain2-visita05-v1":"replay-H",
    "BKL046-NGC6341-PSF-zona-v1":"replica-da-H",
    "BKL046-NGC288-calibrazioni-alternative-v1":"replay-H",
    "BKL046-NGC288-saturazione-riferimenti-v1":"replay-H",
    "BKL046-NGC288-associazioni-MAST-v1":"replay-H",
}
EXCLUDED=(stat.FILE_ATTRIBUTE_REPARSE_POINT|stat.FILE_ATTRIBUTE_OFFLINE|stat.FILE_ATTRIBUTE_ENCRYPTED)
ALLOCATED=ctypes.WinDLL("kernel32",use_last_error=True).GetCompressedFileSizeW
ALLOCATED.argtypes=[wintypes.LPCWSTR,ctypes.POINTER(wintypes.DWORD)]
ALLOCATED.restype=wintypes.DWORD


def identity(path):
    if path.resolve(strict=True)!=path:
        raise ValueError(f"Redirected path: {path}")
    for parent in path.parents:
        if parent.lstat().st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Redirected parent: {parent}")
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_file_attributes&EXCLUDED:
        raise ValueError(f"Nonordinary file: {path}")
    return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns


def allocate(path):
    high=wintypes.DWORD()
    ctypes.set_last_error(0)
    low=ALLOCATED(str(path),ctypes.byref(high))
    if low==0xffffffff and ctypes.get_last_error():
        raise ctypes.WinError(ctypes.get_last_error())
    return high.value<<32|low


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def emit(path,value):
    raw=json.dumps(value,indent=2,sort_keys=True)+"\n"
    with path.open("x",encoding="utf-8",newline="\n") as file:
        file.write(raw)


def scan(inventory,result):
    records=[]
    for row in json.loads(inventory.read_bytes())["largestSingleLinkReplicas"]:
        path=Path(row["path"])
        if path.suffix.lower()!=".fits" or len(path.parts)<4:
            continue
        label=path.parts[1]
        if REPLICAS.get(label)!=path.parts[2]:
            continue
        counterpart=BASE/label/Path(*path.parts[3:])
        if not counterpart.is_file():
            continue
        before=identity(path)
        original=identity(counterpart)
        if before[2]!=original[2] or before[:2]==original[:2]:
            continue
        wanted=digest(counterpart)
        if digest(path)!=wanted or identity(path)!=before or identity(counterpart)!=original:
            continue
        records.append(dict(path=path.as_posix(),reference=counterpart.as_posix(),
                            sha256=wanted,logicalBytes=before[2],allocatedBefore=allocate(path)))
        if len(records)==20:
            break
    emit(result,dict(schema="BKL046_NTFS_REPLICA_COMPRESSION_INTENT_V1",count=len(records),files=records))


def compress(plan,result):
    before=shutil.disk_usage(BASE).free
    rows=[]
    compact=Path(os.environ["SystemRoot"])/"System32"/"compact.exe"
    registered=json.loads(plan.read_bytes())
    if registered["schema"]!="BKL046_NTFS_REPLICA_COMPRESSION_INTENT_V1" or not 1<=registered["count"]<=20:
        raise ValueError("Missing or oversized replica intent")
    with result.open("x",encoding="utf-8",newline="\n") as output:
        for record in registered["files"]:
            path=Path(record["path"])
            original=Path(record["reference"])
            if (path.drive!="O:" or len(path.parts)<4 or REPLICAS.get(path.parts[1])!=path.parts[2]
                    or original!=BASE/path.parts[1]/Path(*path.parts[3:]) or path.suffix.lower()!=".fits"):
                raise ValueError(f"Invalid target: {path}")
            observed=identity(path)
            wanted=record["sha256"]
            if observed[2]!=record["logicalBytes"] or digest(path)!=wanted or digest(original)!=wanted:
                raise ValueError(f"Replica changed since inventory: {path}")
            allocated=allocate(path)
            proc=subprocess.run([str(compact),"/C","/Q",str(path)],cwd=path.parent,
                                stdin=subprocess.DEVNULL,capture_output=True,timeout=150)
            if identity(path)!=observed or digest(path)!=wanted:
                raise ValueError(f"Modified content or file identity: {path}")
            if proc.returncode or not path.lstat().st_file_attributes&stat.FILE_ATTRIBUTE_COMPRESSED:
                raise RuntimeError(f"Compression unsuccessful: {path} (exit {proc.returncode})")
            row=dict(record,allocatedBefore=allocated,allocatedAfter=allocate(path),identityUnchanged=True)
            rows.append(row)
            output.write(json.dumps(row)+"\n")
            output.flush()
            os.fsync(output.fileno())
        summary=dict(schema="BKL046_NTFS_REPLICA_COMPRESSION_ATTESTATION_V1",files=len(rows),
                     freeBefore=before,freeAfter=shutil.disk_usage(BASE).free,
                     reclaimedFileBytes=sum(row["allocatedBefore"]-row["allocatedAfter"] for row in rows))
        output.write(json.dumps(summary)+"\n")
        print(json.dumps(summary))


if __name__=="__main__":
    if os.environ.get("COMPUTERNAME","").upper()!="DSG-SHARED":
        raise RuntimeError("Run only in DSG-Shared")
    action,first,second=sys.argv[1:]
    {"scan":scan,"compress":compress}[action](Path(first),Path(second))
