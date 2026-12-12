"""Native BN parent candidate. Admission and request authorization belong to its launcher."""
import ctypes
from ctypes import wintypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
from types import ModuleType

COORDINATOR = Path(r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1")
OUTPUT = Path("//172.30.246.1/DSG-H-Codex$/coordinatore-r4-bkl046/BKL046-BN-native")
RUNTIME_PINS = {
    "CURRENT.json":"da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json":"61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "original-parent-adapter.cjs":"2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2",
    "ARB-R4.md":"2b606209643ceba56301bdbab9b6c259108a4eaa7d746355b59a6e936a148917",
    "RQ-R4.md":"d22a9eae87e9ed19284b2dc867c5b5012b428f2457c71478c3c94da5ea818abb",
}
BINDING = "BKL046_BN_PARENT_BARRIER_V1"
PYTHON = "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
PINNED_PARENT = "71e25689b5118d7a9b666da7bc573b617794a8a9897b8ab9b1c0403cd433f830"
PINNED_OWNER = "d9f3970b5c0999cf4145691df0470323595a887ec8c86db8d27bf264c23775ca"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def exact(path, pin, maximum=256<<10):
    info=path.lstat()
    require(stat.S_ISREG(info.st_mode) and not getattr(info,"st_file_attributes",0)&0x400,
            "BN_RUNTIME_INPUT_IS_NOT_ORDINARY")
    with path.open("rb") as stream:
        raw=stream.read(maximum+1)
    require(0<len(raw)<=maximum and sha256(raw).hexdigest()==pin,"BN_PIN_MISMATCH:"+path.name)
    return raw


def load(path,pin,name):
    module=ModuleType(name)
    exec(compile(exact(path,pin),name,"exec"),module.__dict__)
    return module


def interactive_session():
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    session_id=kernel.ProcessIdToSessionId
    session_id.argtypes=[wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)]
    session_id.restype=wintypes.BOOL
    current=wintypes.DWORD()
    if not session_id(os.getpid(),ctypes.byref(current)):
        raise ctypes.WinError(ctypes.get_last_error())
    require(current.value>0,"BN_INTERACTIVE_SESSION_REQUIRED")
    return current.value


def reviewed_scope(operation, request_pin):
    require(type(operation) is str and re.fullmatch(r"[a-f0-9]{32}",operation),"BN_OPERATION_INVALID")
    require(type(request_pin) is str and re.fullmatch(r"[a-f0-9]{64}",request_pin),"BN_REQUEST_PIN_INVALID")


def verify_canonical():
    for name,pin in RUNTIME_PINS.items():
        exact(COORDINATOR/name,pin)


def audit(archive):
    require(os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED","BN_WRONG_HOST")
    session=interactive_session()
    verify_canonical()
    retained=load(archive/"BKL046-BN-padre-originale-v630/padre.py",PINNED_PARENT,"bn_retained_parent")
    owner=load(archive/"BKL046-BN-processo-originale-v618/proprietario.py",PINNED_OWNER,"bn_owner")
    require(owner.file_sha(Path(sys.executable))==PYTHON,"BN_PYTHON_CHANGED")
    require(owner.file_sha(owner.PI)==owner.PI_SHA,"BN_PIXINSIGHT_CHANGED")
    free=shutil.disk_usage(OUTPUT.parent).free
    require(free>=1<<30,"BN_INSUFFICIENT_STORAGE")
    return retained,owner,{"host":"DSG-SHARED","session":session,
        "r4FilesVerified":len(RUNTIME_PINS),"freeBytes":free,"outputRootExists":OUTPUT.is_dir()}


def emit(path,value):
    raw=(json.dumps(value,separators=(",",":"))+"\n").encode()
    with path.open("xb") as file:
        file.write(raw)
        file.flush()
        os.fsync(file.fileno())


def run_admitted_parent(archive, operation, request_pin):
    """The launcher must authenticate the request before it invokes this function."""
    reviewed_scope(operation,request_pin)
    retained,owner,environment=audit(archive)
    require(environment["outputRootExists"],"BN_APPROVED_OUTPUT_ROOT_ABSENT")
    info=OUTPUT.lstat()
    require(stat.S_ISDIR(info.st_mode) and not getattr(info,"st_file_attributes",0)&0x400,
            "BN_OUTPUT_IS_NOT_ORDINARY")
    observer_path=archive/"BKL046-BN-testimone-Win32-v598/osserva.py"
    observer,scope,destination,pins=retained.prepare_bound(observer_path,operation,COORDINATOR/"state",
                                                          archive,OUTPUT,request_pin)
    require(scope["protocol"]==BINDING and scope["pid"]==os.getpid(),"BN_WRONG_PARENT")
    entry=destination/"capture-entry.js"
    command=owner.native_command(entry,pins[entry.name])
    require(command[-1]=="-r="+str(entry),"BN_NATIVE_COMMAND_DIVERGED")

    def ready(owned, _child):
        emit(destination/"window-ready.json",{"scope":scope,"child":owned.identity(),"staged":pins,
            "folder":str(destination),"session":environment["session"],"captureMode":"native"})

    result=retained.run_owned(owner,command,owner.PI,owner.PI_SHA,observer,ready,600)
    emit(destination/"window-exit.json",result)
    return {"scope":scope,"witness":result,"staged":pins,"observedExclusiveGuard":True,
            "nativeCommandVerified":True}


if __name__=="__main__":
    if len(sys.argv)!=3 or sys.argv[1]!="audit":
        raise SystemExit("Only the read-only audit is available through this entry point.")
    _,_,facts=audit(Path(sys.argv[2]))
    print(json.dumps({**facts,"nativeCommandExecuted":False,"admissionRequested":False}))
