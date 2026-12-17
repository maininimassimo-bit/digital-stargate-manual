"""Read the isolated SCM witness receipt and check its removal independently."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
import winreg

HOME = Path("O:/BKL046-MARS-ZTF-V9-Preflight-Pacchetto-SCM-20261207")
WRAPPER = "6aec845f24030eb138a148bf985e5cd36b53c6c51ea4c06efa846e0c10bd9b0a"
TAG = re.compile(r"[0-9a-f]{12}")
CANONICAL = "DSGMarsV13Operator"
STOPPED, ABSENT, MARKED = 1, 1060, 1072
REPARSE = stat.FILE_ATTRIBUTE_REPARSE_POINT


class Status(ct.Structure):
    _fields_ = [(name,w.DWORD) for name in
                ("type","state","controls","winError","serviceError","checkpoint","hint","pid","flags")]


class ProcessEntry(ct.Structure):
    _fields_ = [("size",w.DWORD),("usage",w.DWORD),("pid",w.DWORD),("heap",ct.c_size_t),
                ("module",w.DWORD),("threads",w.DWORD),("parent",w.DWORD),("priority",w.LONG),
                ("flags",w.DWORD),("exe",w.WCHAR*260)]


def bind(dll,name,args,returns):
    func = getattr(dll,name)
    func.argtypes = args
    func.restype = returns
    return func


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


class Windows:
    def __init__(self):
        svc, kern = (ct.WinDLL(name,use_last_error=True) for name in ("advapi32","kernel32"))
        self.open_scm = bind(svc,"OpenSCManagerW",[w.LPCWSTR,w.LPCWSTR,w.DWORD],w.HANDLE)
        self.open_service = bind(svc,"OpenServiceW",[w.HANDLE,w.LPCWSTR,w.DWORD],w.HANDLE)
        self.close_service = bind(svc,"CloseServiceHandle",[w.HANDLE],w.BOOL)
        self.status = bind(svc,"QueryServiceStatusEx",
            [w.HANDLE,ct.c_int,ct.c_void_p,w.DWORD,ct.POINTER(w.DWORD)],w.BOOL)
        self.snapshot = bind(kern,"CreateToolhelp32Snapshot",[w.DWORD,w.DWORD],w.HANDLE)
        self.first = bind(kern,"Process32FirstW",[w.HANDLE,ct.POINTER(ProcessEntry)],w.BOOL)
        self.next = bind(kern,"Process32NextW",[w.HANDLE,ct.POINTER(ProcessEntry)],w.BOOL)
        self.close = bind(kern,"CloseHandle",[w.HANDLE],w.BOOL)

    def query(self,name):
        scm = self.open_scm(None,None,1)
        if not scm:
            raise ct.WinError(ct.get_last_error())
        try:
            handle = self.open_service(scm,name,4)
            if not handle:
                error = ct.get_last_error()
                return dict(openError=error)
            try:
                status,needed = Status(),w.DWORD()
                if not self.status(handle,0,ct.byref(status),ct.sizeof(status),ct.byref(needed)):
                    raise ct.WinError(ct.get_last_error())
                return dict(openError=0,state=status.state,pid=status.pid)
            finally:
                self.close_service(handle)
        finally:
            self.close_service(scm)

    def pixinsight_closed(self):
        handle = self.snapshot(2,0)
        if not handle or handle==ct.c_void_p(-1).value:
            raise ct.WinError(ct.get_last_error())
        try:
            entry = ProcessEntry()
            entry.size = ct.sizeof(entry)
            if not self.first(handle,ct.byref(entry)):
                raise ct.WinError(ct.get_last_error())
            while True:
                if entry.exe.casefold()=="pixinsight.exe":
                    return False
                if not self.next(handle,ct.byref(entry)):
                    err = ct.get_last_error()
                    if err!=18:  # ERROR_NO_MORE_FILES
                        raise ct.WinError(err)
                    return True
        finally:
            self.close(handle)

    def canonical_disabled(self):
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                r"SYSTEM\CurrentControlSet\Services"+"\\"+CANONICAL) as handle:
            start,kind = winreg.QueryValueEx(handle,"Start")
        return kind==winreg.REG_DWORD and start==4 and self.query(CANONICAL)==dict(openError=0,state=STOPPED,pid=0)


def unique_pairs(items):
    result = {}
    for key,value in items:
        require(key not in result,"DUPLICATE_RECEIPT_KEY")
        result[key] = value
    return result


def exists_without_redirect(path):
    try:
        info = path.stat(follow_symlinks=False)
    except FileNotFoundError:
        return False
    require(not info.st_file_attributes&REPARSE,"REPARSE_PATH")
    return True


def expected(tag):
    require(TAG.fullmatch(tag) is not None,"INVALID_LAB_TAG")
    return "DsgZtfSondaLab"+tag,Path("C:/Program Files")/("DSG-ZTF-SondaLab-"+tag)


def check(record,tag,query,root_exists,canonical_disabled,pixinsight_closed):
    name,root = expected(tag)
    require(type(record) is dict,"RECEIPT_FORMAT")
    # These members are emitted even when the controller stops early.
    mandatory = {"service","root","qualified","deleted","stage","processExit","serviceResult",
                 "recovery","canonicalStillDisabled","pixInsightClosed","complete.json"}
    optional = {"scmExit","error","error.json","controllerError"}
    require(mandatory <= record.keys() <= mandatory | optional,"RECEIPT_FIELDS")
    require(record.get("service")==name and record.get("root")==str(root),"RECEIPT_SCOPE")
    require(record.get("qualified") is True and record.get("deleted") is True
            and record.get("stage")=="verified" and record.get("recovery") is None
            and "error" not in record and "error.json" not in record
            and "controllerError" not in record and type(record.get("scmExit",0)) is int and record.get("scmExit",0)==0
            and type(record.get("processExit")) is int and record["processExit"]==0
            and record.get("canonicalStillDisabled") is True and record.get("pixInsightClosed") is True,
            "INCOMPLETE_RECEIPT")
    service = record.get("serviceResult")
    require(type(service) is dict and type(service.get("clientSession")) is int and service["clientSession"]>0,
            "RECEIPT_CLIENT_SESSION")
    body = dict(schema="BKL046_SCM_PIPE_LOOP_RESULT_V1",service=name,session=0,
        clientSession=service["clientSession"],serviceSidVerified=True,restricted=True,
        bothPeerHandlesVerified=True,bothPipeDirectionsVerified=True,dpapiRoundTrip=True,
        actualIssuerPermits=False,pixInsightStarted=False)
    require(set(service)==set(body) and all(type(service[k]) is type(v) and service[k]==v for k,v in body.items()),
            "RECEIPT_SESSION0")
    complete = record.get("complete.json")
    require(type(complete) is dict and set(complete)=={"issuerAcknowledged","observerAcknowledged"}
            and all(value is True for value in complete.values()),"RECEIPT_ACK")
    state = query(name)
    if state.get("openError")==MARKED:
        raise ValueError("LAB_MARKED_FOR_DELETE")
    require(state==dict(openError=ABSENT),"LAB_ABSENCE_UNCONFIRMED")
    require(root_exists(root) is False,"LAB_DIRECTORY_REMAINS")
    require(canonical_disabled() and pixinsight_closed(),"CANONICAL_STATE_CHANGED")
    return dict(localLabCleanupVerified=True, restrictedSession0Recorded=True,
                serviceDatabaseOpenError=ABSENT, canonicalStillDisabled=True,
                pixInsightClosed=True, nativeAdmissionRequested=False)


def inspect(report):
    window = Windows()
    require(os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED","VM_SCOPE")
    require(exists_without_redirect(HOME) and exists_without_redirect(HOME/"Collauda-SCM-Sonda-v2.ps1"),
            "ORIGINAL_WRAPPER_UNAVAILABLE")
    require(sha256((HOME/"Collauda-SCM-Sonda-v2.ps1").read_bytes()).hexdigest()==WRAPPER,"ORIGINAL_WRAPPER_CHANGED")
    if report is None:
        return dict(win32Canonical=window.query(CANONICAL),canonicalDisabled=window.canonical_disabled(),
                    pixInsightClosed=window.pixinsight_closed(),
                    receipts=len(list(HOME.glob("riscontro-SCM-*.json"))),nativeAdmissionRequested=False)
    match = re.fullmatch(r"riscontro-SCM-([0-9a-f]{12})\.json",report)
    require(match is not None,"RECEIPT_FILENAME")
    path = HOME/report
    require(exists_without_redirect(path),"RECEIPT_MISSING")
    with path.open("rb") as stream:
        raw = stream.read(65537)
    require(len(raw)<=65536,"RECEIPT_SIZE")
    receipt = json.loads(raw,object_pairs_hook=unique_pairs)
    result = check(receipt,match[1],window.query,exists_without_redirect,window.canonical_disabled,
                   window.pixinsight_closed)
    return dict(receiptSha256=sha256(raw).hexdigest(),**result)


if __name__=="__main__":
    require(len(sys.argv)<=2,"UNEXPECTED_ARGUMENTS")
    print(json.dumps(inspect(sys.argv[1] if len(sys.argv)==2 else None),sort_keys=True))