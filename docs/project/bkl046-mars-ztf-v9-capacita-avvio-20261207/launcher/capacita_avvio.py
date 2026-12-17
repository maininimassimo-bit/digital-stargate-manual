"""Measure prelaunch headroom for the reviewed BKL-046 work directory."""
import ctypes as ct
from ctypes import wintypes as w
from pathlib import Path
import shutil

from canale_xspd import LIMIT as XSPD_LIMIT
from cattura_finestra import CAP as FRAME_LIMIT
from conferma import require
from consegna_piano import CAP as PLAN_ENVELOPE_LIMIT
from custodia_ztf import ARTIFACTS
from fonte_r4 import RECORD_LIMIT,identity

KIB=1024
MIB=1024*KIB
GIB=1024*MIB
MIN_PHYSICAL=8*GIB
MIN_COMMIT=12*GIB
ARTIFACT_COUNTS={
    "gaiaObservation":1,"xspdBefore":2,"xspdAfter":2,"calibration":2,
    "calibratedImage":2,"console":2,"model":2,"identityExport":2,
    "treatedImage":1,"afterSnapshot":1,
}
WORK_METADATA={
    "candidata-pjsr.js":256*KIB,
    "piano-firmato.json":128*KIB,
    "piano-risolto.json":128*KIB,
    "avvio-native.js":512*KIB,
    "signed-plan-envelope.json":PLAN_ENVELOPE_LIMIT,
    "m20-terminal-transcript.json":12*KIB,
    "native-original.json":2048,
    "close-observed-window.json":4096,
    "close-intent.json":RECORD_LIMIT,
    "exit-release-evidence.json":RECORD_LIMIT,
}


class PerformanceInfo(ct.Structure):
    _fields_=[("size",w.DWORD)] + [(name,ct.c_size_t) for name in (
        "commitTotal","commitLimit","commitPeak","physicalTotal","physicalAvailable",
        "systemCache","kernelTotal","kernelPaged","kernelNonpaged","pageSize")] + [
        (name,w.DWORD) for name in ("handles","processes","threads")]


def available_memory():
    data=PerformanceInfo()
    data.size=ct.sizeof(data)
    get=ct.WinDLL("psapi",use_last_error=True).GetPerformanceInfo
    get.argtypes=(ct.POINTER(PerformanceInfo),w.DWORD)
    get.restype=w.BOOL
    if not get(ct.byref(data),data.size):
        raise ct.WinError(ct.get_last_error())
    require(data.pageSize>0 and data.commitLimit>=data.commitTotal,"ZTF_CAPACITY_WINDOWS_COUNTERS")
    return dict(physicalBytes=data.physicalAvailable*data.pageSize,
                commitBytes=(data.commitLimit-data.commitTotal)*data.pageSize)


def allocation_unit(root):
    get=ct.WinDLL("kernel32",use_last_error=True).GetDiskFreeSpaceW
    get.argtypes=(w.LPCWSTR,)+(ct.POINTER(w.DWORD),)*4
    get.restype=w.BOOL
    sectors,sector_bytes,free_clusters,total_clusters=(w.DWORD() for _ in range(4))
    if not get(root,ct.byref(sectors),ct.byref(sector_bytes),ct.byref(free_clusters),ct.byref(total_clusters)):
        raise ct.WinError(ct.get_last_error())
    unit=sectors.value*sector_bytes.value
    require(unit>0,"ZTF_CAPACITY_ALLOCATION_UNIT")
    return unit


def allocation(size,unit):
    return ((size+unit-1)//unit)*unit


def tracked_output_bytes(unit):
    artifacts=sum(allocation(ARTIFACTS[role][1],unit)*count for role,count in ARTIFACT_COUNTS.items())
    # In addition to per-field exports, the fragment and the before/after catalog use the same cap.
    return (artifacts+3*allocation(XSPD_LIMIT,unit)+allocation(FRAME_LIMIT,unit)+
            sum(allocation(size,unit) for size in WORK_METADATA.values()))


def volume_capacity(directory,drive):
    root=Path(directory)
    require(root.is_absolute() and root.drive==drive and root.resolve(strict=True)==root,
            "ZTF_CAPACITY_DIRECTORY")
    initial=identity(root,directory=True)
    physical_root=Path(root.anchor)
    require(identity(physical_root,directory=True)[0]==initial[0],"ZTF_CAPACITY_VOLUME")
    unit=allocation_unit(root.anchor)
    free=shutil.disk_usage(root).free
    require(identity(root,directory=True)==initial,"ZTF_CAPACITY_VOLUME_DRIFT")
    return free,unit


def inspect_capacity(work,state=None):
    output_free,output_unit=volume_capacity(work,"O:")
    available=available_memory()
    available["outputBytes"]=output_free
    minimum=dict(physicalBytes=MIN_PHYSICAL,commitBytes=MIN_COMMIT,outputBytes=tracked_output_bytes(output_unit))
    if state is not None:
        registry_free,registry_unit=volume_capacity(state,"K:")
        available["registryBytes"]=registry_free
        minimum["registryBytes"]=4*allocation(RECORD_LIMIT,registry_unit)
    return dict(available=available,minimum=minimum,trackedArtifactsOnly=True,nativePeakMeasured=False)


def enforce_capacity(evidence):
    for name,value in evidence["minimum"].items():
        require(evidence["available"][name]>=value,"ZTF_CAPACITY_"+name.upper())
    return True


def prelaunch_capacity(work,state=None):
    return enforce_capacity(inspect_capacity(work,state))
