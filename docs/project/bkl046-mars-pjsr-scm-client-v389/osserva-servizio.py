"""Read-only SCM and token checks for the local issuer endpoint."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
from socket import gethostname
import sys
import winreg

HERE=Path(__file__).parent
ROOT=HERE.parent
SERVICE="DSGMarsPjsrIssuer"
ACCOUNT="NT SERVICE\\"+SERVICE
SID="S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"
CONTROL=Path("C:/Program Files/DSG-MARS-PJSR-1719-Control")
IMAGE=CONTROL/"runtime/python/python.exe"
IMAGE_PIN="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
LIVE_PIN="3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"
TOKEN_PIN="eaab417a9b3a6d2bd3164d6d7e3236c9ca25deeb197ed5cba0c7fa265b77d49f"
api=ct.WinDLL("advapi32",use_last_error=True)


class Status(ct.Structure):
    _fields_=[(key,w.DWORD) for key in ("serviceType","state","controls","winError","serviceError",
                                       "checkpoint","waitHint","pid","flags")]


for name,args,kind in (
    ("OpenSCManagerW",[w.LPCWSTR,w.LPCWSTR,w.DWORD],w.HANDLE),
    ("OpenServiceW",[w.HANDLE,w.LPCWSTR,w.DWORD],w.HANDLE),
    ("QueryServiceStatusEx",[w.HANDLE,ct.c_int,ct.c_void_p,w.DWORD,ct.POINTER(w.DWORD)],w.BOOL),
    ("CloseServiceHandle",[w.HANDLE],w.BOOL),
):
    call=getattr(api,name)
    call.argtypes=args
    call.restype=kind


def need(ok,error):
    if not ok:
        raise ValueError(error)


def service_status(name):
    scm=api.OpenSCManagerW(None,None,1)
    if not scm:
        raise ct.WinError(ct.get_last_error())
    service=None
    try:
        service=api.OpenServiceW(scm,name,4)
        if not service:
            error=ct.get_last_error()
            if error==1060:
                return None
            raise ct.WinError(error)
        row=Status()
        needed=w.DWORD()
        if not api.QueryServiceStatusEx(service,0,ct.byref(row),ct.sizeof(row),ct.byref(needed)):
            raise ct.WinError(ct.get_last_error())
        return {key:getattr(row,key) for key,_ in row._fields_}
    finally:
        if service:
            api.CloseServiceHandle(service)
        api.CloseServiceHandle(scm)


def load(relative,pin):
    file=ROOT/relative
    raw=file.read_bytes()
    need(sha256(raw).hexdigest()==pin,"PJSR_BROKER_SCM_DEPENDENCY")
    namespace={"__file__":str(file),"__name__":"read_only_scm_dependency"}
    exec(compile(raw,str(file),"exec"),namespace)
    return namespace


def configuration():
    requested=("ImagePath","ObjectName","Type","ServiceSidType","RequiredPrivileges")
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SYSTEM\CurrentControlSet\Services"+chr(92)+SERVICE) as service:
        return {key:winreg.QueryValueEx(service,key)[0] for key in requested}


def validate_status(row):
    need(row is not None,"PJSR_BROKER_SCM_ABSENT")
    need(row["state"]==4 and row["serviceType"]==16 and row["pid"]>0 and
         row["winError"]==0 and row["serviceError"]==0,"PJSR_BROKER_SCM_NOT_RUNNING")
    return row["pid"]


def validate_identity(facts,sid):
    need(facts["session"]==0 and Path(facts["exe"])==IMAGE and sid==SID,
         "PJSR_BROKER_SCM_PROCESS_IDENTITY")


def observe(configuration_pin):
    need(gethostname().upper()=="DSG-SHARED" and re.fullmatch("[a-f0-9]{64}",configuration_pin),
         "PJSR_BROKER_SCM_SCOPE")
    first=service_status(SERVICE)
    pid=validate_status(first)
    config=configuration()
    command=f'"{IMAGE}" -I -S -B "{CONTROL/"service/host_servizio.py"}" {configuration_pin}'
    need(config==dict(ImagePath=command,ObjectName=ACCOUNT,Type=16,ServiceSidType=3,
                     RequiredPrivileges=["SeChangeNotifyPrivilege"]),"PJSR_BROKER_SCM_CONFIGURATION")
    live=load("BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",LIVE_PIN)
    token=load("BKL046-MARS-PJSR-chiave-servizio-v370/custodia_dpapi.py",TOKEN_PIN)
    identity=load("BKL046-MARS-PJSR-workload-v372/workload.py",
                  "3388b6e5c36f0110d3cda029a09fd31575a65652b7564dfbcf0d6c584eb84f5b")
    with live["LiveProcess"](pid) as process:
        facts=process.observe()
        sid=identity["client_identity"](pid,token["SidAndAttributes"])["sid"]
        validate_identity(facts,sid)
        need(IMAGE.resolve(strict=True)==IMAGE,"PJSR_BROKER_SCM_RUNTIME_PATH")
        with IMAGE.open("rb") as stream:
            need(file_digest(stream,"sha256").hexdigest()==IMAGE_PIN,"PJSR_BROKER_SCM_RUNTIME_PIN")
        need(service_status(SERVICE)==first and configuration()==config and process.observe()==facts,
             "PJSR_BROKER_SCM_DRIFT")
        return {"pid":pid,"identity":facts["creationFiletime"]+":"+sid}


if __name__=="__main__":
    try:
        if len(sys.argv)!=2:
            raise ValueError("PJSR_BROKER_SCM_ARGUMENT")
        print(json.dumps(observe(sys.argv[1]),sort_keys=True,separators=(",",":")))
    except (OSError,ValueError) as error:
        print(str(error),file=sys.stderr)
        raise SystemExit(13) from None