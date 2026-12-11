"""Commit an exact scoped receipt with one signer invocation on NTFS."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat

kernel=ct.WinDLL("kernel32",use_last_error=True)
kernel.CreateFileW.argtypes=(w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE)
kernel.CreateFileW.restype=w.HANDLE
kernel.CloseHandle.argtypes=(w.HANDLE,)
kernel.CloseHandle.restype=w.BOOL
kernel.MoveFileExW.argtypes=(w.LPCWSTR,w.LPCWSTR,w.DWORD)
kernel.MoveFileExW.restype=w.BOOL
INVALID=ct.c_void_p(-1).value
REF=re.compile("[a-f0-9]{64}")
SCOPE="DSG_PI_COMMON_COORDINATOR_R18_R2"


def require(condition,reason):
    if not condition:
        raise ValueError(reason)


def digest(value):
    return sha256(value).hexdigest()


def encode(row):
    return json.dumps(row,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()


def inspect(path,want_dir=False):
    info=path.lstat()
    require(not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT and
            ((stat.S_ISDIR(info.st_mode) if want_dir else stat.S_ISREG(info.st_mode) and info.st_nlink==1)),
            "R18_JOURNAL_OBJECT")
    return (info.st_dev,info.st_ino,info.st_birthtime_ns) if want_dir else (
            info.st_dev,info.st_ino,info.st_birthtime_ns,info.st_size,info.st_mtime_ns)


def present(path):
    try:
        path.lstat()
        return True
    except FileNotFoundError:
        return False


@contextmanager
def handle(path,access,share,create,flags):
    initial=kernel.CreateFileW(str(path),access,share,None,create,flags,None)
    if initial==INVALID:
        code=ct.get_last_error()
        if code==32 and share==0:
            raise ValueError("R18_JOURNAL_BUSY")
        raise ct.WinError(code)
    try:
        yield
    finally:
        if not kernel.CloseHandle(initial):
            raise ct.WinError(ct.get_last_error())


def read(path):
    initial=inspect(path)
    with path.open("rb") as stream:
        raw=stream.read(16385)
    require(0<len(raw)<=16384 and inspect(path)==initial,"R18_JOURNAL_READBACK")
    return raw


def durable_new(path,raw):
    staging=path.with_suffix(".writing")
    with staging.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    require(read(staging)==raw,"R18_JOURNAL_WRITEBACK")
    move(staging,path)


def move(source,target):
    require(not present(target),"R18_JOURNAL_NO_REPLACE")
    inspect(source)
    if not kernel.MoveFileExW(str(source),str(target),8):
        raise ct.WinError(ct.get_last_error())


def commit_receipt(directory,*,role,policy_sha256,subject_sha256,body_raw,issue,verify,checkpoint=None):
    """Retry only from an already verified durable receipt. Ambiguity stays held."""
    root=Path(directory)
    require(root.is_absolute() and root.drive=="O:" and root.resolve(strict=True)==root and
            role in ("ARB","RQ") and REF.fullmatch(policy_sha256) and REF.fullmatch(subject_sha256) and
            type(body_raw) is bytes and 0<len(body_raw)<=4096 and callable(issue) and callable(verify),
            "R18_JOURNAL_CONFIG")
    initial=inspect(root,want_dir=True)
    job=digest(encode(dict(scope=SCOPE,role=role,policySha256=policy_sha256,subjectSha256=subject_sha256)))
    intent_raw=encode(dict(schema="R18_RECEIPT_INTENT_V1",job=job,bodySha256=digest(body_raw)))
    lock=root/(job+"-lease.lock")
    intent=root/(job+"-intent.json")
    staged=root/(job+"-staged.json")
    receipt=root/(job+"-receipt.json")
    partial={intent.with_suffix(".writing"),staged.with_suffix(".writing")}

    def observe():
        require(inspect(root,want_dir=True)==initial,"R18_JOURNAL_ROOT_DRIFT")

    def read_verified(file):
        raw=read(file)
        require(verify(raw,body_raw) is True,"R18_JOURNAL_RECEIPT_INVALID")
        observe()
        return raw

    def mark(stage):
        if checkpoint is not None:
            checkpoint(stage)
        observe()

    with handle(root,0x80,3,3,0x02200000):
        with handle(lock,0xc0000000,0,4,0x00200000):
            inspect(lock)
            observe()
            require(not any(present(path) for path in partial),"R18_JOURNAL_PARTIAL_WRITE")
            if present(intent):
                require(read(intent)==intent_raw,"R18_JOURNAL_INTENT_MISMATCH")
                if present(receipt):
                    require(not present(staged),"R18_JOURNAL_AMBIGUOUS_OUTPUT")
                    return "EXISTING",read_verified(receipt)
                require(present(staged),"R18_JOURNAL_INTENT_WITHOUT_RECEIPT")
                raw=read_verified(staged)
                move(staged,receipt)
                require(read_verified(receipt)==raw,"R18_JOURNAL_COMMIT_READBACK")
                return "RECOVERED",raw
            require(not present(staged) and not present(receipt),"R18_JOURNAL_NO_INTENT")
            durable_new(intent,intent_raw)
            mark("intent")
            raw=issue()
            require(type(raw) is bytes and 0<len(raw)<=16384 and verify(raw,body_raw) is True,
                    "R18_JOURNAL_RECEIPT_INVALID")
            durable_new(staged,raw)
            mark("staged")
            move(staged,receipt)
            mark("published")
            require(read_verified(receipt)==raw,"R18_JOURNAL_COMMIT_READBACK")
            return "ISSUED",raw