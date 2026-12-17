"""Reclaim local space with NTFS compression of one byte-verified work file."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import stat
import subprocess
from zipfile import ZipFile

ROOT=Path("O:/BKL046-v1171-locatori-candidata-v1")
FILE=ROOT/"v1171-profilo-normalizzato-candidata.json"
ARCHIVE=ROOT/"BKL046-v1171-locatori-candidata-locale.zip"
STATE=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
PIN="5d5b7791fd0f3dbfec5c46799e854c5440be1055c4de6fcf42133a7ca1a546af"
SIZE=3030115565
BUDGET=337707008

def require(condition,reason):
    if not condition:
        raise ValueError(reason)

def disk_size(path):
    win=ct.WinDLL("kernel32",use_last_error=True)
    fn=win.GetCompressedFileSizeW
    fn.argtypes=[w.LPCWSTR,ct.POINTER(w.DWORD)]
    fn.restype=w.DWORD
    high=w.DWORD()
    ct.set_last_error(0)
    low=fn(str(path),ct.byref(high))
    error=ct.get_last_error()
    if low==0xffffffff and error:
        raise ct.WinError(error)
    return (high.value<<32)|low

def inspect_file():
    info=FILE.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_size==SIZE and
            not info.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,"UNEXPECTED_WORK_FILE")
    return info

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()

if __name__=="__main__":
    require(ROOT.resolve(strict=True)==ROOT,"WORK_DIRECTORY_REDIRECT")
    before=inspect_file()
    state_before=STATE.read_bytes()
    require(digest(FILE)==PIN,"WORK_FILE_PIN")
    with ZipFile(ARCHIVE) as archive:
        require(archive.getinfo(FILE.name).file_size==SIZE,"ARCHIVE_MEMBER_SIZE")
        with archive.open(FILE.name) as member:
            require(file_digest(member,"sha256").hexdigest()==PIN,"ARCHIVED_MEMBER_PIN")
    current=inspect_file()
    stable=("st_dev","st_ino","st_birthtime_ns","st_size","st_mtime_ns","st_file_attributes")
    require(all(getattr(current,key)==getattr(before,key) for key in stable),
            "WORK_FILE_CHANGED_BEFORE_COMPRESSION")
    initial_free=shutil.disk_usage(ROOT).free
    initial_allocated=disk_size(FILE)
    printed=subprocess.run([r"C:\Windows\System32\compact.exe","/C","/Q",FILE.name],cwd=ROOT,
                           capture_output=True,check=False)
    after=inspect_file()
    require((after.st_dev,after.st_ino,after.st_birthtime_ns)==(before.st_dev,before.st_ino,before.st_birthtime_ns),
            "WORK_FILE_IDENTITY_CHANGED")
    require(digest(FILE)==PIN,"WORK_FILE_PIN_AFTER_COMPRESSION")
    require(STATE.read_bytes()==state_before,"R4_STATE_CHANGED")
    if printed.returncode or not after.st_file_attributes&stat.FILE_ATTRIBUTE_COMPRESSED:
        raise RuntimeError(f"NTFS compression status {printed.returncode}: "+
                           printed.stdout.decode("oem",errors="replace")+printed.stderr.decode("oem",errors="replace"))
    free=shutil.disk_usage(ROOT).free
    allocated=disk_size(FILE)
    require(free>initial_free and allocated<initial_allocated,"NO_STORAGE_GAIN")
    print(json.dumps(dict(sha256=PIN,logicalBytes=SIZE,storageBytesBefore=initial_allocated,
                          storageBytesAfter=allocated,storageBytesRecovered=initial_allocated-allocated,
                          freeBytesBefore=initial_free,freeBytesAfter=free,outputBudgetBytes=BUDGET,
                          exceedsPartialOutputBudget=free>=BUDGET,archiveMemberVerified=True,
                          sameFileIdentity=True,canonicalStateIdentical=True,qualifiedNativePeak=False),
                     sort_keys=True))
