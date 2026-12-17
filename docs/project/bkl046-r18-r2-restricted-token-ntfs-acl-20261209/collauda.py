"""Exercise two restricted Windows states against an isolated NTFS ACL layout."""
from collections import Counter
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

ANCHOR_PARENT=Path(os.environ["LOCALAPPDATA"]).resolve(strict=True)

ROOT=Path(__file__).resolve().parent
K=ct.WinDLL("kernel32",use_last_error=True)
A=ct.WinDLL("advapi32",use_last_error=True)
POINTER=ct.c_void_p
INVALID=ct.c_void_p(-1).value


def bind(dll,name,restype,*args):
    method=getattr(dll,name)
    method.argtypes=args
    method.restype=restype
    return method


def must(value):
    if not value:
        raise ct.WinError(ct.get_last_error())
    return value


class SidAttributes(ct.Structure):
    _fields_=[("sid",POINTER),("attributes",w.DWORD)]


class RestrictedSids(ct.Structure):
    _fields_=[("count",w.DWORD),("entries",SidAttributes*1)]


current_process=bind(K,"GetCurrentProcess",w.HANDLE)
current_thread=bind(K,"GetCurrentThread",w.HANDLE)
close=bind(K,"CloseHandle",w.BOOL,w.HANDLE)
free=bind(K,"LocalFree",POINTER,POINTER)
open_process_token=bind(A,"OpenProcessToken",w.BOOL,w.HANDLE,w.DWORD,ct.POINTER(w.HANDLE))
open_thread_token=bind(A,"OpenThreadToken",w.BOOL,w.HANDLE,w.DWORD,w.BOOL,ct.POINTER(w.HANDLE))
token_info=bind(A,"GetTokenInformation",w.BOOL,w.HANDLE,ct.c_int,POINTER,w.DWORD,ct.POINTER(w.DWORD))
sid_from_text=bind(A,"ConvertStringSidToSidW",w.BOOL,w.LPCWSTR,ct.POINTER(POINTER))
sid_to_text=bind(A,"ConvertSidToStringSidW",w.BOOL,POINTER,ct.POINTER(w.LPWSTR))
equal_sid=bind(A,"EqualSid",w.BOOL,POINTER,POINTER)
restrict_token=bind(A,"CreateRestrictedToken",w.BOOL,w.HANDLE,w.DWORD,w.DWORD,POINTER,
                    w.DWORD,POINTER,w.DWORD,ct.POINTER(SidAttributes),ct.POINTER(w.HANDLE))
is_restricted=bind(A,"IsTokenRestricted",w.BOOL,w.HANDLE)
impersonate=bind(A,"ImpersonateLoggedOnUser",w.BOOL,w.HANDLE)
revert=bind(A,"RevertToSelf",w.BOOL)
sddl=bind(A,"ConvertStringSecurityDescriptorToSecurityDescriptorW",
          w.BOOL,w.LPCWSTR,w.DWORD,ct.POINTER(POINTER),ct.POINTER(w.DWORD))
set_security=bind(A,"SetFileSecurityW",w.BOOL,w.LPCWSTR,w.DWORD,POINTER)
create_file=bind(K,"CreateFileW",w.HANDLE,w.LPCWSTR,w.DWORD,w.DWORD,POINTER,w.DWORD,w.DWORD,w.HANDLE)
write_file=bind(K,"WriteFile",w.BOOL,w.HANDLE,POINTER,w.DWORD,ct.POINTER(w.DWORD),POINTER)
read_file=bind(K,"ReadFile",w.BOOL,w.HANDLE,POINTER,w.DWORD,ct.POINTER(w.DWORD),POINTER)
flush=bind(K,"FlushFileBuffers",w.BOOL,w.HANDLE)
move=bind(K,"MoveFileExW",w.BOOL,w.LPCWSTR,w.LPCWSTR,w.DWORD)


get_named_security=bind(A,"GetNamedSecurityInfoW",w.DWORD,w.LPCWSTR,w.DWORD,w.DWORD,
                        ct.POINTER(POINTER),POINTER,ct.POINTER(POINTER),POINTER,ct.POINTER(POINTER))
get_dacl=bind(A,"GetSecurityDescriptorDacl",w.BOOL,POINTER,ct.POINTER(w.BOOL),
              ct.POINTER(POINTER),ct.POINTER(w.BOOL))
get_control=bind(A,"GetSecurityDescriptorControl",w.BOOL,POINTER,ct.POINTER(w.WORD),ct.POINTER(w.DWORD))
get_ace=bind(A,"GetAce",w.BOOL,POINTER,w.DWORD,ct.POINTER(POINTER))
check_membership=bind(A,"CheckTokenMembership",w.BOOL,w.HANDLE,POINTER,ct.POINTER(w.BOOL))


class AclHeader(ct.Structure):
    _fields_=[("revision",w.BYTE),("reserved",w.BYTE),("size",w.WORD),("count",w.WORD)]


def unprivileged():
    admins=POINTER()
    enabled=w.BOOL()
    must(sid_from_text("S-1-5-32-544",ct.byref(admins)))
    try:
        must(check_membership(None,admins,ct.byref(enabled)))
        if enabled.value:
            raise ValueError("This fixture must use an ordinary token")
        return not bool(enabled.value)
    finally:
        free(admins)


def ace_set(acl):
    count=ct.cast(acl,ct.POINTER(AclHeader)).contents.count
    entries=Counter()
    for i in range(count):
        ace=POINTER()
        must(get_ace(acl,i,ct.byref(ace)))
        header=ct.string_at(ace,4)
        length=int.from_bytes(header[2:4],"little")
        entries[ct.string_at(ace,length)]+=1
    return entries


def verify_dacl(path,expected,owner):
    actual,actual_acl,actual_owner=POINTER(),POINTER(),POINTER()
    code=get_named_security(str(path),1,5,ct.byref(actual_owner),None,ct.byref(actual_acl),None,ct.byref(actual))
    if code:
        raise ct.WinError(code)
    expected_acl=POINTER()
    expected_owner=POINTER()
    present,defaulted,control,revision=w.BOOL(),w.BOOL(),w.WORD(),w.DWORD()
    try:
        must(get_dacl(expected,ct.byref(present),ct.byref(expected_acl),ct.byref(defaulted)))
        must(get_control(actual,ct.byref(control),ct.byref(revision)))
        must(sid_from_text(owner,ct.byref(expected_owner)))
        if (not present.value or not expected_acl or not actual_acl or not (control.value&0x1000)
                or not equal_sid(actual_owner,expected_owner) or ace_set(actual_acl)!=ace_set(expected_acl)):
            raise ValueError("The protected ACL or owner differs on readback")
    finally:
        if expected_owner:
            free(expected_owner)
        if actual:
            free(actual)


def inspect(token,kind):
    size=w.DWORD()
    if token_info(token,kind,None,0,ct.byref(size)) or ct.get_last_error()!=122 or not size.value:
        raise RuntimeError("Unexpected token information size")
    buffer=ct.create_string_buffer(size.value)
    must(token_info(token,kind,buffer,size,ct.byref(size)))
    return buffer


@contextmanager
def base_token(access):
    handle=w.HANDLE()
    must(open_process_token(current_process(),access,ct.byref(handle)))
    try:
        yield handle
    finally:
        must(close(handle))


def owner_sid():
    with base_token(8) as base:
        buffer=inspect(base,1)
        owner=SidAttributes.from_buffer(buffer)
        name=w.LPWSTR()
        must(sid_to_text(owner.sid,ct.byref(name)))
        try:
            return name.value
        finally:
            free(ct.cast(name,POINTER))


@contextmanager
def role(sid):
    pointer=POINTER()
    must(sid_from_text(sid,ct.byref(pointer)))
    restricted=w.HANDLE()
    effective=w.HANDLE()
    try:
        with base_token(0x000B) as base:
            restriction=SidAttributes(pointer,0)
            must(restrict_token(base,1,0,None,0,None,1,ct.byref(restriction),ct.byref(restricted)))
        must(impersonate(restricted))
        try:
            must(open_thread_token(current_thread(),8,True,ct.byref(effective)))
            must(is_restricted(effective))
            buffer=inspect(effective,11)
            checked=RestrictedSids.from_buffer(buffer)
            if checked.count!=1 or not equal_sid(checked.entries[0].sid,pointer):
                raise ValueError("Unexpected effective restricting SID")
            yield
        finally:
            must(revert())
    finally:
        if effective:
            must(close(effective))
        if restricted:
            must(close(restricted))
        free(pointer)


def protect(path,owner,custodian,rq,rights,inherit=False):
    flags="OICI" if inherit else ""
    role_a,role_b=rights
    text=(f"D:P(A;{flags};FA;;;{owner})(A;{flags};RC;;;OW)"
          f"(A;{flags};0x{role_a:X};;;{custodian})(A;{flags};0x{role_b:X};;;{rq})")
    desc=POINTER()
    must(sddl(text,1,ct.byref(desc),None))
    try:
        must(set_security(str(path),0x80000004,desc))
        verify_dacl(path,desc,owner)
    finally:
        free(desc)


def write(handle,payload):
    actual=w.DWORD()
    value=ct.create_string_buffer(payload)
    must(write_file(handle,value,len(payload),ct.byref(actual),None))
    if actual.value!=len(payload):
        raise OSError("Short fixture write")
    must(flush(handle))


def probe(path,access,mode=3,payload=None,expected_data=None):
    item=create_file(str(path),access,7,None,mode,0,None)
    if item==INVALID:
        return ct.get_last_error()
    try:
        if payload is not None:
            write(item,payload)
        if expected_data is not None:
            result=ct.create_string_buffer(len(expected_data)+1)
            count=w.DWORD()
            must(read_file(item,result,len(result),ct.byref(count),None))
            if result.raw[:count.value]!=expected_data:
                raise ValueError('Unexpected fixture content')
        return 0
    finally:
        must(close(item))


def evaluate(root,anchor,sid,label):
    if (root.parent!=ROOT or not root.name.startswith("replica-")
            or anchor.parent!=ANCHOR_PARENT or not anchor.name.startswith("rq-acl-anchor-")
            or label not in {"custodian","rq"}):
        raise ValueError("Require a bounded fixture")
    if anchor.stat().st_dev==root.stat().st_dev:
        raise ValueError("Require distinct guest volumes")
    local=root/"local"
    journal=anchor/"journal.log"
    key_file=anchor/"sealed-fixture.bin"
    active=local/"rq.intent"
    with role(sid):
        results={
            "readCustodianMaterial":probe(key_file,1,expected_data=b"public test sentinel"),
            "readJournal":probe(journal,1),
            "appendJournal":probe(journal,4,payload=b"witnessed fixture\n"),
            "overwriteJournal":probe(journal,2),
            "truncateJournal":probe(journal,2,2),
            "deleteJournal":probe(journal,0x10000),
            "changeJournalDacl":probe(journal,0x40000),
            "changeJournalOwner":probe(journal,0x80000),
            "renameJournal":0 if move(str(journal),str(anchor/"renamed.log"),0) else ct.get_last_error(),
            "makeNewAnchorFile":probe(anchor/(label+"-unexpected.bin"),2,1),
            "readRQLocalIntent":probe(active,1),
            "openRQLocalIntentForWrite":probe(active,2),
            "makeNewRQLocalFile":probe(local/(label+"-local.bin"),2,1),
        }
    return dict(role=label,effectiveRestrictedSidVerified=True,win32=results)


def main():
    if os.environ.get("COMPUTERNAME","").upper()!="DSG-SHARED":
        raise RuntimeError("Require the qualification VM")
    ordinary=unprivileged()
    owner=owner_sid()
    roles={role:"S-1-5-21-"+"-".join(str(secrets.randbits(32)) for _ in range(3))+"-1001"
           for role in ("custodian","rq")}
    custodian,rq=roles.values()
    if ANCHOR_PARENT.drive.upper()!="C:" or ROOT.drive.upper()!="O:":
        raise ValueError("Require the qualification volumes C and O")
    with (tempfile.TemporaryDirectory(prefix="replica-",dir=ROOT) as folder,
          tempfile.TemporaryDirectory(prefix="rq-acl-anchor-",dir=ANCHOR_PARENT) as second):
        root=Path(folder).resolve()
        anchor=Path(second).resolve()
        local=root/"local"
        local.mkdir()
        if anchor.stat().st_dev==root.stat().st_dev:
            raise ValueError("Require distinct guest volumes")
        # Owner keeps custody for setup and cleanup. Role access is decided by the restricted SID.
        read=0x1200A9
        write_data=2
        append=4
        protect(anchor,owner,custodian,rq,(read,read),inherit=True)
        protect(local,owner,custodian,rq,(read,read|write_data),inherit=True)
        for directory,name,payload,permissions in (
                (anchor,"journal.log",b"fixture begin\n",(read|append,read)),
                (anchor,"sealed-fixture.bin",b"public test sentinel",(read,0)),
                (local,"rq.intent",b"fixture intent\n",(read,read|write_data))):
            file=directory/name
            file.write_bytes(payload)
            protect(file,owner,custodian,rq,permissions)
        output=[]
        for label,sid in roles.items():
            call=subprocess.run([sys.executable,"-I","-S","-B",str(Path(__file__)),str(root),str(anchor),sid,label],
                                capture_output=True,timeout=12,check=True)
            result=json.loads(call.stdout)
            expected={k:5 for k in result["win32"]}
            expected.update(readJournal=0,readRQLocalIntent=0)
            if label=="custodian":
                expected.update(readCustodianMaterial=0,appendJournal=0)
            else:
                expected.update(openRQLocalIntentForWrite=0,makeNewRQLocalFile=0)
            if result["win32"]!=expected:
                raise ValueError(json.dumps(dict(role=label,observed=result["win32"],expected=expected),sort_keys=True))
            output.append(result)
        if (anchor/"journal.log").read_bytes()!=b"fixture begin\nwitnessed fixture\n":
            raise ValueError("Unexpected journal contents")
        if (anchor/"renamed.log").exists() or any(anchor.glob("*-unexpected.bin")):
            raise ValueError("Unexpected writes outside the expected path")
        if (local/"rq.intent").read_bytes()!=b"fixture intent\n" or not (local/"rq-local.bin").is_file():
            raise ValueError("Unexpected local fixture results")
        return dict(schema="BKL046_R18_RESTRICTED_TOKEN_ACL_FIXTURE_V1",results=output,
                    journalPreserved=True,distinctChildProcesses=True,elevatedSetup=not ordinary,verifiedProtectedAclObjects=5,guestVolumes=["C","O"],
                    scmTouched=False,productionQualified=False,canonicalRegistryAccessed=False,
                    admissionRequested=False,pixInsightStarted=False)


if __name__=="__main__":
    result=evaluate(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:]) if len(sys.argv)>1 else main()
    print(json.dumps(result,sort_keys=True,indent=2))
