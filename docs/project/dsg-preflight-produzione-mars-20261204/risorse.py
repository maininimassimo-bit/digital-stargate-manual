from ctypes import Structure, POINTER, WinDLL, WinError, byref, c_size_t, get_last_error, sizeof
from ctypes.wintypes import BOOL, DWORD
import json
import shutil
import sys


class Performance(Structure):
    _fields_ = [("cb", DWORD)] + [
        (field, c_size_t) for field in ("commitTotal", "commitLimit", "commitPeak", "physicalTotal",
        "physicalAvailable", "systemCache", "kernelTotal", "kernelPaged", "kernelNonpaged", "pageSize")
    ] + [(name,DWORD) for name in ("handleCount","processCount","threadCount")]


def main():
    api=WinDLL("psapi.dll",use_last_error=True).GetPerformanceInfo
    api.argtypes=(POINTER(Performance),DWORD)
    api.restype=BOOL
    sample=Performance()
    sample.cb=sizeof(sample)
    if not api(byref(sample),sample.cb):
        raise WinError(get_last_error())
    disks={}
    for path in sys.argv[1:]:
        usage=shutil.disk_usage(path)
        disks[path[0].upper()]=dict(totalBytes=usage.total,freeBytes=usage.free)
    physical=sample.physicalAvailable*sample.pageSize
    commit=(sample.commitLimit-sample.commitTotal)*sample.pageSize
    return dict(physicalFreeBytes=physical,commitFreeBytes=commit,meets8GiBRam=physical>=8*1024**3,
                meets12GiBCommit=commit>=12*1024**3,disks=disks)


print(json.dumps(main(),sort_keys=True))