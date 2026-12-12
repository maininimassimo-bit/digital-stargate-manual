from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
from pathlib import Path
import sys
import r4_access as a

SID="S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"
for name,args,ret in (
    ("ConvertStringSidToSidW",[w.LPCWSTR,ct.POINTER(ct.c_void_p)],w.BOOL),
    ("CreateRestrictedToken",[w.HANDLE,w.DWORD,w.DWORD,ct.c_void_p,w.DWORD,ct.c_void_p,
          w.DWORD,ct.POINTER(a.SidAttributes),ct.POINTER(w.HANDLE)],w.BOOL),
    ("ImpersonateLoggedOnUser",[w.HANDLE],w.BOOL),
    ("RevertToSelf",[],w.BOOL),
):
    call=getattr(a.security,name)
    call.argtypes=args
    call.restype=ret


def check(ok):
    if not ok:
        raise ct.WinError(ct.get_last_error())


@contextmanager
def restricted():
    group_names=(SID,"S-1-1-0","S-1-5-33")
    inputs=(a.SidAttributes*len(group_names))()
    pointers=[]
    restricted_token=w.HANDLE()
    try:
        for i,sid in enumerate(group_names):
            pointer=ct.c_void_p()
            check(a.security.ConvertStringSidToSidW(sid,ct.byref(pointer)))
            pointers.append(pointer)
            inputs[i].sid=pointer.value
        with a.process_token(0xE) as token:
            check(a.security.CreateRestrictedToken(token,0x9,0,None,0,None,len(inputs),inputs,ct.byref(restricted_token)))
        assert set(group_names)<=a.restricted_sids(restricted_token)
        check(a.security.ImpersonateLoggedOnUser(restricted_token))
        try:
            yield
        finally:
            check(a.security.RevertToSelf())
    finally:
        if restricted_token:
            a.kernel.CloseHandle(restricted_token)
        for pointer in pointers:
            a.kernel.LocalFree(pointer)


def main():
    before=(a.STATE/"active.json").read_bytes()
    state=a.STATE.lstat()
    pin=":".join(str(v) for v in (state.st_dev,state.st_ino,state.st_birthtime_ns))
    prior=a.probe_matrix()
    ordinary_writable=sum(code==0 for row in prior.values() for code in row.values())
    assert ordinary_writable>0
    with restricted():
        report=a.probe_matrix()
        da=a.read_state(pin)
    after=(a.STATE/"active.json").read_bytes()
    assert before==after and da["activeSha256"]==sha256(before).hexdigest()
    permitted=[role+"."+action for role,row in report.items() for action,code in row.items() if code==0]
    other=[{"field":role+"."+action,"code":code} for role,row in report.items()
           for action,code in row.items() if code not in {0,5}]
    result={"schema":"BKL046_MARS_PJSR_WRITE_RESTRICTED_TOKEN_FIXTURE_V1",
            "canonicalReadSucceeded":da["readable"],"ordinaryWriteHandlesAllowed":ordinary_writable,
            "restrictedWriteHandlesAllowed":permitted,"unexpectedCodes":other,
            "allRestrictedWritesDenied":a.writes_denied(report),"canonicalBytesUnchanged":True,
            "serviceTokenTested":False,"pixInsightStarted":False}
    raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    with Path(sys.argv[1]).open("xb") as file:
        file.write(raw)
    print(sha256(raw).hexdigest())

if __name__=="__main__":
    main()
