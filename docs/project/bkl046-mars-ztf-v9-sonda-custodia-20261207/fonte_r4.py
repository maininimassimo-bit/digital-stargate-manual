"""Read the three common R4 records and attribute them to retained process handles."""
from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import re
import stat

OPERATION = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
RECORD_LIMIT = 8192
INVALID = ct.c_void_p(-1).value
kernel = ct.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.argtypes = [w.LPCWSTR,w.DWORD,w.DWORD,ct.c_void_p,w.DWORD,w.DWORD,w.HANDLE]
kernel.CreateFileW.restype = w.HANDLE
kernel.OpenProcess.argtypes = [w.DWORD,w.BOOL,w.DWORD]
kernel.OpenProcess.restype = w.HANDLE
kernel.GetProcessTimes.argtypes = [w.HANDLE,*([ct.POINTER(w.FILETIME)]*4)]
kernel.GetProcessTimes.restype = w.BOOL
kernel.ProcessIdToSessionId.argtypes = [w.DWORD,ct.POINTER(w.DWORD)]
kernel.ProcessIdToSessionId.restype = w.BOOL
kernel.WaitForSingleObject.argtypes = [w.HANDLE,w.DWORD]
kernel.WaitForSingleObject.restype = w.DWORD
kernel.CloseHandle.argtypes = [w.HANDLE]
kernel.CloseHandle.restype = w.BOOL


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def identity(path,*,directory=False):
    row=path.lstat()
    correct_kind=stat.S_ISDIR(row.st_mode) if directory else stat.S_ISREG(row.st_mode) and row.st_nlink==1
    need(correct_kind and not row.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,
         "ZTF_R4_REGISTRY_OBJECT_TYPE")
    return (row.st_dev,row.st_ino,row.st_birthtime_ns) if directory else record_identity(row)


def record_identity(row):
    return row.st_dev,row.st_ino,row.st_birthtime_ns,row.st_size,row.st_mtime_ns


def open_record(path):
    # Hold the acquired view against concurrent writes/deletes until the snapshot completes.
    handle=kernel.CreateFileW(str(path),0x80000000,1,None,3,0x00200000,None)
    if handle==INVALID:
        raise ct.WinError(ct.get_last_error())
    try:
        fd=msvcrt.open_osfhandle(handle,os.O_RDONLY|os.O_BINARY)
    except BaseException:
        kernel.CloseHandle(handle)
        raise
    try:
        return os.fdopen(fd,"rb")
    except BaseException:
        os.close(fd)
        raise


def absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return
    raise ValueError("ZTF_R4_RELEASE_PRESENT")


def from_pairs(pairs):
    result={}
    for key,value in pairs:
        need(key not in result,"ZTF_R4_DUPLICATE_FIELD")
        result[key]=value
    return result


class ProcessWitness:
    def __init__(self,pid,creation,session):
        need(type(pid) is int and 0<pid<=0xffffffff and type(session) is int and session>=0 and
             type(creation) is int and creation>0,"ZTF_R4_PROCESS_PIN")
        handle=kernel.OpenProcess(0x101000,False,pid)
        if not handle:
            raise ct.WinError(ct.get_last_error())
        self.handle,self.pid,self.creation,self.session=handle,pid,creation,session
        try:
            self.check()
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.handle is not None:
            handle,self.handle=self.handle,None
            kernel.CloseHandle(handle)

    def check(self):
        need(self.handle is not None and kernel.WaitForSingleObject(self.handle,0)==258,
             "ZTF_R4_ORIGINAL_EXITED")
        times=[w.FILETIME() for _ in range(4)]
        session=w.DWORD()
        if not kernel.GetProcessTimes(self.handle,*(ct.byref(it) for it in times)) or not kernel.ProcessIdToSessionId(self.pid,ct.byref(session)):
            raise ct.WinError(ct.get_last_error())
        creation=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime
        need(creation==self.creation and session.value==self.session and
             kernel.WaitForSingleObject(self.handle,0)==258,"ZTF_R4_PROCESS_IDENTITY")


def assert_operation(record,operation=OPERATION):
    need(type(record) is dict and record.get("protocol")=="DSG_PI_SERIAL_V1" and
         record.get("milestone")=="BKL-046" and operation in {OPERATION,"BKL046_MARS_ZTF_ORIENTATION_ONLY"} and
         record.get("operation")==operation,"ZTF_R4_OPERATION")
    return True


def observe_operation_readonly(state):
    """Report only whether the live record names the target operation. No admission."""
    path=state/"active.json"
    with open_record(path) as stream:
        raw=stream.read(RECORD_LIMIT+1)
        need(0<len(raw)<=RECORD_LIMIT,"ZTF_R4_RECORD_BOUNDS")
    return assert_operation(json.loads(raw,object_pairs_hook=from_pairs))


class ReadAuthority:
    def __init__(self,state,*,directory_id,reservation,original,guardian,caller_pid,record_pins,operation=OPERATION):
        need(type(state) is Path or isinstance(state,Path),"ZTF_R4_DIRECTORY")
        need(state.is_absolute() and state.resolve(strict=True)==state and
             re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}",reservation),
             "ZTF_R4_SCOPE")
        need(type(caller_pid) is int and caller_pid>0 and original.session>0,"ZTF_R4_PARENT_SCOPE")
        self.state,self.directory_id,self.reservation=state,tuple(directory_id),reservation
        self.original,self.guardian,self.caller_pid=original,guardian,caller_pid
        self.operation=operation
        self.names=("active.json",f"{reservation}-acquired.json",f"{reservation}-original.json")
        need(set(record_pins)==set(self.names) and all(re.fullmatch(r"[a-f0-9]{64}",pin)
             for pin in record_pins.values()),"ZTF_R4_RECORD_PIN_CONFIGURATION")
        self.record_pins=dict(record_pins)
        self.baseline=None

    def read(self):
        need(identity(self.state,directory=True)==self.directory_id,"ZTF_R4_REGISTRY_DIRECTORY")
        release=self.state/f"{self.reservation}-released.json"
        absent(release)
        self.original.check()
        self.guardian.check()
        snapshots={}
        with ExitStack() as guard:
            opened={}
            for name in self.names:
                path=self.state/name
                prior=identity(path)
                stream=guard.enter_context(open_record(path))
                need(prior==record_identity(os.fstat(stream.fileno())),"ZTF_R4_RECORD_IDENTITY")
                opened[name]=(path,prior,stream)
            for name,(path,prior,stream) in opened.items():
                raw=stream.read(RECORD_LIMIT+1)
                need(0<len(raw)<=RECORD_LIMIT and len(raw)==prior[3] and digest(raw)==self.record_pins[name],
                     "ZTF_R4_RECORD_PIN")
                snapshots[name]=raw
            need(snapshots[self.names[0]]==snapshots[self.names[1]],"ZTF_R4_ACQUIRED_DIFFERS")
            active=json.loads(snapshots[self.names[0]],object_pairs_hook=from_pairs)
            assert_operation(active,self.operation)
            need(active["reservation"]==self.reservation and
                 type(active["coordinatorPid"]) is int and active["coordinatorPid"]==self.guardian.pid,
                 "ZTF_R4_GUARDIAN_SCOPE")
            original=json.loads(snapshots[self.names[2]],object_pairs_hook=from_pairs)
            expected=dict(pid=self.original.pid,creationFiletime=self.original.creation,callerPid=self.caller_pid)
            need(type(original) is dict and set(original)==set(expected) and all(
                    type(original[key]) is int and original[key]==value for key,value in expected.items()),
                 "ZTF_R4_ORIGINAL_SCOPE")
            absent(release)
            self.original.check()
            self.guardian.check()
            need(identity(self.state,directory=True)==self.directory_id,"ZTF_R4_REGISTRY_DIRECTORY")
            current={name:previous for name,(path,previous,stream) in opened.items()
                     if previous==identity(path)==record_identity(os.fstat(stream.fileno()))}
            need(len(current)==len(self.names) and (self.baseline is None or self.baseline==current),
                 "ZTF_R4_REGISTRY_RECORD_DRIFT")
            self.baseline=current
        return dict(operation=self.operation,reservation=self.reservation,session=self.original.session,
                    originalParentPid=self.original.pid,activeSha256=self.record_pins[self.names[0]],
                    originalSha256=self.record_pins[self.names[2]])
