"""Compress a single historical disk image in place under an exclusive handle."""
import argparse
import ctypes as c
from ctypes import wintypes as w
from hashlib import file_digest
import json
import msvcrt
import os
from pathlib import Path
import shutil
import stat


SOURCE=Path(r"O:\BKL046-CALACS-Linux-lab-v1\ngc288-seed-offline.iso")
LENGTH=2126436352
SHA="5f7f5a03f1ad3bb383b59611deec567b77c3ab2d469ea8ed74d9fe063d36e9e7"
COMPRESSED=0x800
KERNEL=c.WinDLL("kernel32",use_last_error=True)
CREATE=KERNEL.CreateFileW
CREATE.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
CREATE.restype=w.HANDLE
IOCTL=KERNEL.DeviceIoControl
IOCTL.argtypes=[w.HANDLE,w.DWORD,w.LPVOID,w.DWORD,w.LPVOID,w.DWORD,c.POINTER(w.DWORD),w.LPVOID]
IOCTL.restype=w.BOOL
CLOSE=KERNEL.CloseHandle
CLOSE.argtypes=[w.HANDLE]
CLOSE.restype=w.BOOL


class StandardInfo(c.Structure):
    _fields_=[("allocation",c.c_int64),("size",c.c_int64),("links",w.DWORD),
              ("deletePending",c.c_ubyte),("isDirectory",c.c_ubyte)]


INFO=KERNEL.GetFileInformationByHandleEx
INFO.argtypes=[w.HANDLE,c.c_int,w.LPVOID,w.DWORD]
INFO.restype=w.BOOL


def info(handle):
    value=StandardInfo()
    if not INFO(handle,1,c.byref(value),c.sizeof(value)):
        raise c.WinError(c.get_last_error())
    if value.deletePending or value.isDirectory or value.links!=1 or value.size!=LENGTH:
        raise ValueError("Unexpected file state")
    return value


def compression(handle,format_code):
    mode=c.c_ushort(format_code)
    returned=w.DWORD()
    if not IOCTL(handle,0x0009c040,c.byref(mode),c.sizeof(mode),None,0,c.byref(returned),None):
        raise c.WinError(c.get_last_error())


def retained_identity(st):
    return st.st_ino,st.st_dev,st.st_size,st.st_mtime_ns,st.st_ctime_ns


def file_hash(stream):
    stream.seek(0)
    return file_digest(stream,"sha256").hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    if os.environ.get("COMPUTERNAME","").casefold()!="dsg-shared" or args.output.exists():
        raise ValueError("Unexpected execution context")
    if SOURCE.resolve(strict=True)!=SOURCE or SOURCE.lstat().st_file_attributes!=stat.FILE_ATTRIBUTE_ARCHIVE:
        raise ValueError("Unexpected source path or attributes")
    back=args.backup.resolve(strict=True)
    if back==SOURCE or back.stat().st_size!=LENGTH:
        raise ValueError("Unexpected archive copy")
    with back.open("rb") as stream:
        if file_hash(stream)!=SHA:
            raise ValueError("Archive copy does not match the frozen digest")
    before=shutil.disk_usage(SOURCE.anchor).free
    raw=CREATE(str(SOURCE),0xc0000000,0,None,3,0x08200000,None)
    if raw==c.c_void_p(-1).value:
        raise c.WinError(c.get_last_error())
    try:
        descriptor=msvcrt.open_osfhandle(raw,os.O_BINARY|os.O_RDWR)
    except OSError:
        CLOSE(raw)
        raise
    with os.fdopen(descriptor,"rb") as stream:
        start=os.fstat(stream.fileno())
        old=info(raw)
        if old.allocation!=2126438400 or file_hash(stream)!=SHA:
            raise ValueError("Original file does not match frozen allocation and digest")
        print("EXCLUSIVE_SOURCE_AND_BACKUP_VERIFIED",flush=True)
        compression(raw,1)
        try:
            finish=os.fstat(stream.fileno())
            new=info(raw)
            if (file_hash(stream)!=SHA or retained_identity(start)!=retained_identity(finish)
                    or new.allocation>=old.allocation):
                raise ValueError("Compression did not preserve the required file state")
        except Exception:
            compression(raw,0)
            raise
    source_stat=SOURCE.stat()
    if not source_stat.st_file_attributes&COMPRESSED:
        raise ValueError("Compressed attribute not visible")
    after=shutil.disk_usage(SOURCE.anchor).free
    report=dict(schema="BKL046_MARS_V9_O_NTFS_OFFLINE_ISO_COMPRESSION_V1",file="ngc288-seed-offline.iso",
                retainedLogicalBytes=LENGTH,matchedSourceAndArchiveSha256=SHA,
                exclusiveHandleUsed=True,identityAndTimesRetained=True,
                allocatedBytesBefore=old.allocation,allocatedBytesAfter=new.allocation,
                reclaimedAllocationBytes=old.allocation-new.allocation,freeBytesBefore=before,
                freeBytesAfter=after,pinnedTrackedArtifactMinimumBytes=698503168,
                trackedMinimumSatisfied=after>=698503168,extraScratchCapacityQualified=False,
                filesRemoved=0,admissionRequested=False)
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2)
        out.write("\n")
    print(json.dumps(report),flush=True)


if __name__=="__main__":
    main()
