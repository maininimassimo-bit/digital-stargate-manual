"""Verify read/execute runtime ACLs against two real restricted primary tokens."""
from contextlib import contextmanager
import ast
import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest,sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile


ROOT = Path(__file__).parent
PLAN_PIN = "5a5aa6e684e272cbb6e9e89bdd3c0d1dc542f0b2c9cb379fda0c64c30e10bd49"
ACL = Path("O:/BKL046-R18-R2-Custodia-ACL-Token-Ristretti-20261209/collauda.py")
PREVIOUS = Path("O:/BKL046-R18-R2-Custodia-Runtime-Privato-20261209")
WORKER = Path("O:/BKL046-R18-R2-Custodia-Registro-Consumo-20261209/collauda.py")
INSTALLED = Path(r"C:\Program Files\DSG-MARS-v12-Signer\python")


def exact(path,wanted):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def dump(path,obj):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(obj,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


PLAN = json.loads(exact(ROOT/"protocollo.json",PLAN_PIN))
adapter = exact(ACL,PLAN["aclHelperSha256"]).decode("ascii").split("\nANCHOR_PARENT=",1)
adapter = adapter[0]+adapter[1][adapter[1].index("\n"):]
adapter = adapter[:adapter.index("\ndef child(")] if "\ndef child(" in adapter else adapter[:adapter.index('\nif __name__')]
ns = {"__name__":"fixture_only","__file__":str(ACL)}
exec(compile(adapter,str(ACL),"exec"),ns)

CHECKS = r"""
create_directory=bind(K,"CreateDirectoryW",w.BOOL,w.LPCWSTR,POINTER)
def role_sids(sid):
    return {sid,"S-1-1-0","S-1-5-32-545"}

def check_restrictions(token,sid):
    must(is_restricted(token))
    frame=inspect(token,11)
    class Restricting(ct.Structure):
        _fields_=[("count",w.DWORD),("entries",SidAttributes*3)]
    groups=Restricting.from_buffer(frame)
    if groups.count!=3:
        raise ValueError("Unexpected count of restricting SIDs")
    actual=set()
    for entry in groups.entries:
        name=w.LPWSTR()
        must(sid_to_text(entry.sid,ct.byref(name)))
        try:
            actual.add(name.value)
        finally:
            free(ct.cast(name,POINTER))
    if actual!=role_sids(sid):
        raise ValueError("Restricting SID set differs")
def test_namespace(runtime,foreign_report):
    sample=runtime/"Lib"/"json"/"__init__.py"
    def directory_code(path):
        return 0 if create_directory(str(path),None) else ct.get_last_error()
    return {
        "readExe":probe(runtime/"python.exe",0x80000000),
        "readExecuteExe":probe(runtime/"python.exe",0xA0000000),
        "readStdlib":probe(sample,0x80000000),
        "writeStdlib":probe(sample,0x40000000),
        "deleteStdlib":probe(sample,0x10000),
        "changeStdlibDacl":probe(sample,0x40000),
        "changeStdlibOwner":probe(sample,0x80000),
        "addFileRoot":probe(runtime/"fixture-new-root.txt",0x40000000,1),
        "addFileLib":probe(runtime/"Lib"/"fixture-new-lib.txt",0x40000000,1),
        "addFileDlls":probe(runtime/"DLLs"/"fixture-new-dlls.txt",0x40000000,1),
        "addDirectory":directory_code(runtime/"Lib"/"fixture-new-folder"),
        "writeForeignReport":probe(foreign_report,0x40000000),
    }
"""


class Startup(ct.Structure):
    _fields_ = [("cb",w.DWORD),("reserved",w.LPWSTR),("desktop",w.LPWSTR),("title",w.LPWSTR),
                ("x",w.DWORD),("y",w.DWORD),("xsize",w.DWORD),("ysize",w.DWORD),
                ("xchars",w.DWORD),("ychars",w.DWORD),("fill",w.DWORD),("flags",w.DWORD),
                ("show",w.WORD),("reserved_bytes",w.WORD),("reserved_ptr",ct.c_void_p),
                ("stdin",w.HANDLE),("stdout",w.HANDLE),("stderr",w.HANDLE)]


class ProcessInfo(ct.Structure):
    _fields_ = [("process",w.HANDLE),("thread",w.HANDLE),("pid",w.DWORD),("tid",w.DWORD)]


def create_child(token,sid,path,command,work):
    start = Startup()
    start.cb = ct.sizeof(start)
    proc = ProcessInfo()
    bind = ns["bind"]
    create = bind(ns["A"],"CreateProcessAsUserW",w.BOOL,w.HANDLE,w.LPCWSTR,w.LPWSTR,ct.c_void_p,
                  ct.c_void_p,w.BOOL,w.DWORD,ct.c_void_p,w.LPCWSTR,ct.POINTER(Startup),ct.POINTER(ProcessInfo))
    wait = bind(ns["K"],"WaitForSingleObject",w.DWORD,w.HANDLE,w.DWORD)
    resume = bind(ns["K"],"ResumeThread",w.DWORD,w.HANDLE)
    terminate = bind(ns["K"],"TerminateProcess",w.BOOL,w.HANDLE,w.DWORD)
    exit_code = bind(ns["K"],"GetExitCodeProcess",w.BOOL,w.HANDLE,ct.POINTER(w.DWORD))
    buf = ct.create_unicode_buffer(subprocess.list2cmdline([str(path),"-I","-S","-B","-c",command]))
    if not create(token,str(path),buf,None,None,False,0x08000004,None,str(work),ct.byref(start),ct.byref(proc)):
        return {"launched":False,"win32":ct.get_last_error()}
    try:
        verified = w.HANDLE()
        ns["must"](ns["open_process_token"](proc.process,8,ct.byref(verified)))
        try:
            ns["check_restrictions"](verified,sid)
        finally:
            ns["must"](ns["close"](verified))
        if resume(proc.thread)!=1:
            raise OSError("Unexpected suspend count for restricted child")
        state = wait(proc.process,18000)
        if state==258:
            ns["must"](terminate(proc.process,124))
            if wait(proc.process,5000)!=0:
                raise RuntimeError("Restricted child did not terminate")
            raise RuntimeError("Restricted child ran past its deadline")
        if state!=0:
            raise ct.WinError(ct.get_last_error())
        code = w.DWORD()
        ns["must"](exit_code(proc.process,ct.byref(code)))
        return {"launched":True,"exitCode":int(code.value),"primarySidVerifiedBeforeResume":True}
    finally:
        if wait(proc.process,0)==258:
            ns["must"](terminate(proc.process,125))
            if wait(proc.process,5000)!=0:
                raise RuntimeError("Restricted fixture process remains live")
        ns["must"](ns["close"](proc.thread))
        ns["must"](ns["close"](proc.process))


@contextmanager
def primary(sid):
    pointers = []
    restricted = w.HANDLE()
    try:
        for value in sorted(ns["role_sids"](sid)):
            pointer = ct.c_void_p()
            ns["must"](ns["sid_from_text"](value,ct.byref(pointer)))
            pointers.append(pointer)
        entries = (ns["SidAttributes"]*len(pointers))(*(ns["SidAttributes"](p,0) for p in pointers))
        with ns["base_token"](0x000B) as token:
            ns["must"](ns["restrict_token"](token,1,0,None,0,None,len(pointers),entries,ct.byref(restricted)))
        ns["check_restrictions"](restricted,sid)
        yield restricted
    finally:
        if restricted:
            ns["must"](ns["close"](restricted))
        for pointer in pointers:
            ns["free"](pointer)


@contextmanager
def effective(sid):
    token = w.HANDLE()
    with primary(sid) as restricted:
        ns["must"](ns["impersonate"](restricted))
        try:
            ns["must"](ns["open_thread_token"](ns["current_thread"](),8,True,ct.byref(token)))
            ns["check_restrictions"](token,sid)
            yield
        finally:
            ns["must"](ns["revert"]())
            if token:
                ns["must"](ns["close"](token))

def enumerate_runtime(root):
    for p in sorted(root.rglob("*")):
        stat_info = p.lstat()
        if stat_info.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Unexpected alias in private runtime")
        yield p.relative_to(root).as_posix(),p


def verify_runtime(root,manifest):
    dirs,files = set(),set()
    for leaf,path in enumerate_runtime(root):
        if path.is_dir():
            dirs.add(leaf)
            continue
        row = manifest["files"][leaf]
        with path.open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=row["sha256"] or f.tell()!=row["bytes"]:
                raise ValueError(f"Runtime bytes differ: {leaf}")
        files.add(leaf)
    if dirs!=set(manifest["directories"]) or files!=set(manifest["files"]):
        raise ValueError("Private runtime roster differs")


CHILD = r"""
runtime,report,other,sid = Path(RUNTIME),Path(REPORT),Path(OTHER),SID
if Path(sys.executable).absolute()!=runtime/"python.exe" or not sys.flags.isolated or not sys.flags.no_site:
    raise ValueError("Child executable or flags differ")
with base_token(8) as token:
    check_restrictions(token,sid)
for module in ("ctypes","json","hashlib","subprocess"):
    origin=Path(sys.modules[module].__file__).resolve()
    if not origin.is_relative_to(runtime):
        raise ValueError("Unexpected import outside copied runtime")
result={"primarySidVerified":True,"importsInsideRuntime":True,"access":test_namespace(runtime,other)}
report.write_text(json.dumps(result,sort_keys=True),encoding="ascii")
"""


def main(output):
    manifest = json.loads(exact(PREVIOUS/"runtime.json",PLAN["runtimeInventorySha256"]))
    prev = json.loads(exact(PREVIOUS/"riscontro.json",PLAN["runtimeReportSha256"]))
    if not prev["result"]["newInertFileCreationSucceededWhileHeld"]:
        raise ValueError("Previous namespace control is missing")
    text = exact(WORKER,PLAN["workerSourceSha256"]).decode("utf-8")
    imports = "\n".join(ast.get_source_segment(text,node) for node in ast.parse(text).body
                        if isinstance(node,(ast.Import,ast.ImportFrom)))
    if not imports:
        raise ValueError("Exact worker declarations missing")
    ns["unprivileged"]()
    exec(compile(CHECKS,"<namespace probes>","exec"),ns)
    owner = ns["owner_sid"]()
    def unique_sid():
        return "S-1-5-21-18533652-32417123-44882915-"+str(10000+secrets.randbelow(1000000000))
    role_a,role_b = unique_sid(),unique_sid()
    if role_a==role_b:
        raise ValueError("Fixture role collision")
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    records = []
    with tempfile.TemporaryDirectory(prefix="dsg-r18-runtime-acl-",dir=parent) as work:
        task = Path(work).resolve(strict=True)
        if task.parent!=parent or not task.name.startswith("dsg-r18-runtime-acl-"):
            raise ValueError("Unexpected scratch scope")
        runtime = shutil.copytree(INSTALLED,task/"python")
        verify_runtime(runtime,manifest)
        protect = ns["protect"]
        read_execute = 0x1200A9
        write_report = 0x120116
        report_dir = task/"reports"
        report_dir.mkdir()
        a,b = (report_dir/f"{name}.json" for name in ("custodian","rq"))
        for path in (a,b):
            path.touch(exist_ok=False)
        for directory in (task,runtime,report_dir):
            protect(directory,owner,role_a,role_b,(read_execute,read_execute))
        protect(a,owner,role_a,role_b,(write_report,read_execute))
        protect(b,owner,role_a,role_b,(read_execute,write_report))
        for _,path in enumerate_runtime(runtime):
            protect(path,owner,role_a,role_b,(read_execute,read_execute))
        allowed = {"readExe","readExecuteExe","readStdlib"}
        for label,sid,report,other in (("custodian",role_a,a,b),("rq",role_b,b,a)):
            with effective(sid):
                thread_codes = ns["test_namespace"](runtime,other)
            if set(thread_codes)==set() or any(code!=(0 if key in allowed else 5) for key,code in thread_codes.items()):
                raise ValueError(f"Unexpected restricted access: {label} {thread_codes}")
            code = adapter+"\n"+imports+"\n"+CHECKS+"\n"
            code += "RUNTIME="+repr(str(runtime))+"\nREPORT="+repr(str(report))+"\nOTHER="+repr(str(other))+"\nSID="+repr(sid)+"\n"+CHILD
            with primary(sid) as restricted:
                launched = create_child(restricted,sid,runtime/"python.exe",code,runtime)
            child = None
            if launched["launched"] and launched["exitCode"]==0:
                child = json.loads(report.read_text(encoding="ascii"))
                if not child["primarySidVerified"] or not child["importsInsideRuntime"] or child["access"]!=thread_codes:
                    raise ValueError("Primary token report differs from restricted checks")
            elif report.stat().st_size:
                raise ValueError("A failed worker produced a partial report")
            records.append({"role":label,"effectiveThreadChecks":thread_codes,"restrictedProcess":launched,"child":child})
        marker = runtime/"Lib"/"owner-control.txt"
        with marker.open("x",encoding="ascii") as writer:
            writer.write("inert")
        marker.unlink()
        verify_runtime(runtime,manifest)
    dump(output,{"schema":PLAN["schema"],"protocolSha256":PLAN_PIN,"protectedFiles":len(manifest["files"]),
                 "protectedRuntimeDirs":len(manifest["directories"])+1,"records":records,
                 "ownerCanStillCreate":True,"runtimeBytesPreserved":True,
                 "bothChildrenRanImportProbe":all(x["child"] is not None for x in records),
                 "nativeExecutions":0,"signatures":0,"scmQualified":False,"productionQualified":False})


if __name__=="__main__":
    main(Path(sys.argv[1]))

