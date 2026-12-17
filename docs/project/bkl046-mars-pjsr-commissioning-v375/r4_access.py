"""Read-only token and access checks for the broker commissioning probe."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
from pathlib import Path
import stat

STATE=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
kernel=ct.WinDLL("kernel32",use_last_error=True)
security=ct.WinDLL("advapi32",use_last_error=True)
INVALID=ct.c_void_p(-1).value


class SidAttributes(ct.Structure):
    _fields_=[("sid",ct.c_void_p),("attributes",w.DWORD)]


class TokenGroups(ct.Structure):
    _fields_=[("count",w.DWORD),("groups",SidAttributes*1)]


for dll,name,args,result in (
    (kernel,"GetCurrentProcess",[],w.HANDLE),
    (kernel,"CloseHandle",[w.HANDLE],w.BOOL),
    (kernel,"LocalFree",[ct.c_void_p],ct.c_void_p),
    (kernel,"CreateFileW",[w.LPCWSTR,w.DWORD,w.DWORD,ct.c_void_p,w.DWORD,w.DWORD,w.HANDLE],w.HANDLE),
    (security,"OpenProcessToken",[w.HANDLE,w.DWORD,ct.POINTER(w.HANDLE)],w.BOOL),
    (security,"GetTokenInformation",[w.HANDLE,w.DWORD,ct.c_void_p,w.DWORD,ct.POINTER(w.DWORD)],w.BOOL),
    (security,"ConvertSidToStringSidW",[ct.c_void_p,ct.POINTER(ct.c_void_p)],w.BOOL),
    (security,"IsTokenRestricted",[w.HANDLE],w.BOOL),
):
    call=getattr(dll,name)
    call.argtypes=args
    call.restype=result


def need(ok,error):
    if not ok:
        raise ValueError(error)


def sid_text(pointer):
    result=ct.c_void_p()
    if not security.ConvertSidToStringSidW(pointer,ct.byref(result)):
        raise ct.WinError(ct.get_last_error())
    try:
        return ct.wstring_at(result)
    finally:
        kernel.LocalFree(result)


@contextmanager
def process_token(access=8):
    token=w.HANDLE()
    if not security.OpenProcessToken(kernel.GetCurrentProcess(),access,ct.byref(token)):
        raise ct.WinError(ct.get_last_error())
    try:
        yield token
    finally:
        kernel.CloseHandle(token)


def restricted_sids(token):
    need(security.IsTokenRestricted(token),"PJSR_PROBE_TOKEN_UNRESTRICTED")
    length=w.DWORD()
    security.GetTokenInformation(token,11,None,0,ct.byref(length))
    need(0<length.value<=65536,"PJSR_PROBE_TOKEN_SIZE")
    raw=ct.create_string_buffer(length.value)
    if not security.GetTokenInformation(token,11,raw,length,ct.byref(length)):
        raise ct.WinError(ct.get_last_error())
    count=w.DWORD.from_buffer(raw).value
    offset=TokenGroups.groups.offset
    need(0<count<=256 and offset+count*ct.sizeof(SidAttributes)<=length.value,"PJSR_PROBE_TOKEN_GROUPS")
    rows=(SidAttributes*count).from_buffer(raw,offset)
    return {sid_text(entry.sid) for entry in rows}


def verify_service_token(expected):
    with process_token() as token:
        groups=restricted_sids(token)
    need(expected in groups and "S-1-5-33" in groups,"PJSR_PROBE_TOKEN_NOT_WRITE_RESTRICTED")


def access_code(path,mask):
    # OPEN_EXISTING only. No handle is ever used to change bytes, ACLs or attributes.
    result=kernel.CreateFileW(str(path),mask,7,None,3,0x02200000,None)
    if result==INVALID:
        return ct.get_last_error()
    kernel.CloseHandle(result)
    return 0


def probe_matrix(state=STATE):
    paths={"state":state,"coordinatorRoot":state.parent,"projectRoot":state.parent.parent,
           "volumeRoot":state.parent.parent.parent}
    fields={"addFile":2,"addDirectory":4,"deleteChild":64,"writeEa":16,"writeAttributes":256,
            "delete":65536,"writeDac":262144,"writeOwner":524288}
    report={}
    for role,path in paths.items():
        report[role]={name:access_code(path,mask) for name,mask in fields.items()}
    for name in ("host.lock","active.json"):
        path=state/name
        if not path.exists():
            need(name!="host.lock","PJSR_PROBE_LOCK_MISSING")
            continue
        report[name]={k:access_code(path,v) for k,v in fields.items() if k not in
                      {"addDirectory","deleteChild"}} | {"append":access_code(path,4)}
    return report


def writes_denied(report):
    return bool(report) and all(code==5 for row in report.values() for code in row.values())


def record_identity(info):
    need(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and 0<info.st_size<=8192 and
         not info.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,"PJSR_PROBE_R4_RECORD_TYPE")
    return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_birthtime_ns


def read_state(expected,state=STATE):
    def directory():
        row=state.lstat()
        need(stat.S_ISDIR(row.st_mode) and state.resolve(strict=True)==state and
             not row.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,"PJSR_PROBE_R4_DIRECTORY")
        return ":".join(str(v) for v in (row.st_dev,row.st_ino,row.st_birthtime_ns))
    need(directory()==expected,"PJSR_PROBE_R4_DIRECTORY_PIN")
    path=state/"active.json"
    try:
        before=record_identity(path.lstat())
    except FileNotFoundError:
        need(not path.exists() and directory()==expected,"PJSR_PROBE_R4_DRIFT")
        return {"readable":True,"activePresent":False,"activeSha256":None}
    import os
    with path.open("rb") as file:
        need(record_identity(os.fstat(file.fileno()))==before,"PJSR_PROBE_R4_HANDLE_DRIFT")
        body=file.read(8193)
        need(len(body)==before[2] and before==record_identity(os.fstat(file.fileno()))==
             record_identity(path.lstat()),"PJSR_PROBE_R4_RECORD_DRIFT")
    need(directory()==expected,"PJSR_PROBE_R4_DRIFT")
    return {"readable":True,"activePresent":True,"activeSha256":sha256(body).hexdigest()}
