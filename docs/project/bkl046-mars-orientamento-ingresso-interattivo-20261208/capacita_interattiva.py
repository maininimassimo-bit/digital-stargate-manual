"""Read the VM capacity held in the existing MARS start contract."""
import ctypes as ct
from ctypes import wintypes as w
from pathlib import Path
import shutil

from conferma import require

GIB = 1024**3
MINIMUM = dict(physical=8*GIB, commit=12*GIB, output=698503168, registry=32768)


class Performance(ct.Structure):
    _fields_ = [("length",w.DWORD)] + [(item,ct.c_size_t) for item in
                ("commitTotal","commitLimit","commitPeak","physicalTotal","physicalAvailable",
                 "systemCache","kernelTotal","kernelPaged","kernelNonpaged","pageSize")] + [
                ("handles",w.DWORD),("processes",w.DWORD),("threads",w.DWORD)]


read_performance = ct.WinDLL("psapi",use_last_error=True).GetPerformanceInfo
read_performance.argtypes = [ct.POINTER(Performance),w.DWORD]
read_performance.restype = w.BOOL


def read_capacity(work, registry):
    row=Performance(length=ct.sizeof(Performance))
    if not read_performance(ct.byref(row),ct.sizeof(row)):
        raise ct.WinError(ct.get_last_error())
    require(row.commitLimit >= row.commitTotal and row.pageSize > 0, "ZTF_CAPACITY_COUNTERS")
    return dict(physical=row.physicalAvailable*row.pageSize,
                commit=(row.commitLimit-row.commitTotal)*row.pageSize,
                output=shutil.disk_usage(Path(work)).free,registry=shutil.disk_usage(Path(registry)).free)


def require_capacity(work, registry):
    result=read_capacity(work,registry)
    insufficient=[key for key,limit in MINIMUM.items() if result[key]<limit]
    require(not insufficient, "ZTF_CAPACITY_"+"_".join(insufficient).upper())
    return True
