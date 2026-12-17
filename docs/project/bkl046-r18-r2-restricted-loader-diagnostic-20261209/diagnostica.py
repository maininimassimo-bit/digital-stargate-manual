"""Separate interpreter and Windows startup failures in the private R18 fixture."""
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile


root = Path(__file__).parent
authority = "36411d75f4de400bdd0d215b366e4cf8d14814b7008cf23083161a502a8a79c9"
prior = Path("O:/BKL046-R18-R2-Custodia-Runtime-ACL-20261209")


def verified(path,digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


plan = json.loads(verified(root/"protocollo.json",authority))
receipt = json.loads(verified(prior/"riscontro.json",plan["aclReceiptSha256"]))
if receipt["bothChildrenRanImportProbe"]:
    raise ValueError("Frozen failing baseline differs")
impl = {"__file__":str(prior/"collauda.py"),"__name__":"startup_test_adapter"}
exec(compile(verified(prior/"collauda.py",plan["aclEngineSha256"]),impl["__file__"],"exec"),impl)
api = impl["ns"]
api["unprivileged"]()
STARTUP,PROC = impl["Startup"],impl["ProcessInfo"]
bind = api["bind"]


def sids(token,info):
    buffer = api["inspect"](token,info)
    count = int(w.DWORD.from_buffer(buffer).value)
    class Groups(ct.Structure):
        _fields_ = [("count",w.DWORD),("entries",api["SidAttributes"]*count)]
    data = Groups.from_buffer(buffer)
    values = {}
    for entry in data.entries:
        name = w.LPWSTR()
        api["must"](api["sid_to_text"](entry.sid,ct.byref(name)))
        try:
            values[name.value] = entry.attributes
        finally:
            api["free"](ct.cast(name,ct.c_void_p))
    return values


def desktop_name():
    dll = ct.WinDLL("user32",use_last_error=True)
    station = bind(dll,"GetProcessWindowStation",w.HANDLE)
    desk = bind(dll,"GetThreadDesktop",w.HANDLE,w.DWORD)
    thread = bind(api["K"],"GetCurrentThreadId",w.DWORD)
    get = bind(dll,"GetUserObjectInformationW",w.BOOL,w.HANDLE,ct.c_int,ct.c_void_p,w.DWORD,ct.POINTER(w.DWORD))
    def name(handle):
        buffer = ct.create_unicode_buffer(256)
        size = w.DWORD()
        api["must"](get(handle,2,buffer,ct.sizeof(buffer),ct.byref(size)))
        return buffer.value
    return name(station())+"\\"+name(desk(thread()))


@contextmanager
def restricted(names):
    pointers = []
    result = w.HANDLE()
    try:
        for name in sorted(names):
            p = ct.c_void_p()
            api["must"](api["sid_from_text"](name,ct.byref(p)))
            pointers.append(p)
        layout = (api["SidAttributes"]*len(pointers))(*(api["SidAttributes"](p,0) for p in pointers))
        with api["base_token"](0x000B) as token:
            api["must"](api["restrict_token"](token,1,0,None,0,None,len(pointers),layout if pointers else None,
                                            ct.byref(result)))
        yield result
    finally:
        if result:
            api["must"](api["close"](result))
        for p in pointers:
            api["free"](p)


def assert_lists(token,expected):
    actual = set(sids(token,11))
    if actual!=expected:
        raise ValueError("Restricting SID list did not match")


def process_case(token,names,exe,args,work,desktop):
    start = STARTUP()
    start.cb = ct.sizeof(start)
    start.desktop = desktop
    proc = PROC()
    create = bind(api["A"],"CreateProcessAsUserW",w.BOOL,w.HANDLE,w.LPCWSTR,w.LPWSTR,ct.c_void_p,
                  ct.c_void_p,w.BOOL,w.DWORD,ct.c_void_p,w.LPCWSTR,ct.POINTER(STARTUP),ct.POINTER(PROC))
    wait = bind(api["K"],"WaitForSingleObject",w.DWORD,w.HANDLE,w.DWORD)
    resume = bind(api["K"],"ResumeThread",w.DWORD,w.HANDLE)
    exit_code = bind(api["K"],"GetExitCodeProcess",w.BOOL,w.HANDLE,ct.POINTER(w.DWORD))
    terminate = bind(api["K"],"TerminateProcess",w.BOOL,w.HANDLE,w.DWORD)
    command = ct.create_unicode_buffer(subprocess.list2cmdline([str(exe),*args]))
    if not create(token,str(exe),command,None,None,False,0x08000004,None,str(work),ct.byref(start),ct.byref(proc)):
        return {"created":False,"win32":ct.get_last_error()}
    try:
        observed = w.HANDLE()
        api["must"](api["open_process_token"](proc.process,8,ct.byref(observed)))
        try:
            assert_lists(observed,names)
        finally:
            api["must"](api["close"](observed))
        if resume(proc.thread)!=1:
            raise OSError("Unexpected suspend count")
        state = wait(proc.process,12000)
        if state==258:
            raise TimeoutError("Fixture process did not exit")
        if state!=0:
            raise ct.WinError(ct.get_last_error())
        code = w.DWORD()
        api["must"](exit_code(proc.process,ct.byref(code)))
        return {"created":True,"restrictedListVerified":True,"exitCode":int(code.value),
                "exitHex":f"0x{code.value:08X}","probeReached":code.value==37}
    finally:
        try:
            if wait(proc.process,0)==258:
                api["must"](terminate(proc.process,125))
                if wait(proc.process,5000)!=0:
                    raise RuntimeError("Test process remains active")
        finally:
            api["must"](api["close"](proc.thread))
            api["must"](api["close"](proc.process))


def check_namespace(token,names,runtime,foreign):
    actual = w.HANDLE()
    api["must"](api["impersonate"](token))
    try:
        api["must"](api["open_thread_token"](api["current_thread"](),8,True,ct.byref(actual)))
        assert_lists(actual,names)
        report = api["test_namespace"](runtime,foreign)
    finally:
        api["must"](api["revert"]())
        if actual:
            api["must"](api["close"](actual))
    return report


def main(output):
    previous_plan = impl["PLAN"]
    manifest = json.loads(verified(impl["PREVIOUS"]/"runtime.json",previous_plan["runtimeInventorySha256"]))
    owner = api["owner_sid"]()
    with api["base_token"](8) as token:
        groups = sids(token,2)
    login, = [name for name,attrs in groups.items() if attrs&0xC0000000==0xC0000000]
    if not login.startswith("S-1-5-5-"):
        raise ValueError("Cannot establish Windows login SID control")
    desktop = desktop_name()
    sid = "S-1-5-21-18533652-32417123-44882915-"+str(10000+secrets.randbelow(1000000000))
    spare = "S-1-5-21-18533652-32417123-44882915-"+str(10000+secrets.randbelow(1000000000))
    if sid==spare:
        raise ValueError("Role SID collision")
    exec(compile(impl["CHECKS"],"<ACL probes>","exec"),api)
    shared = {sid,"S-1-1-0","S-1-5-32-545"}
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    report = []
    role_checks = {}
    with tempfile.TemporaryDirectory(prefix="dsg-r18-loader-diag-",dir=parent) as tmp:
        work = Path(tmp).resolve(strict=True)
        if work.parent!=parent or not work.name.startswith("dsg-r18-loader-diag-"):
            raise ValueError("Unexpected scratch scope")
        runtime = shutil.copytree(impl["INSTALLED"],work/"python")
        impl["verify_runtime"](runtime,manifest)
        unrelated = work/"other-report.txt"
        unrelated.touch(exist_ok=False)
        for directory in (work,runtime):
            api["protect"](directory,owner,sid,spare,(0x1200A9,0x1200A9))
        api["protect"](unrelated,owner,sid,spare,(0x1200A9,0x120116))
        for _,path in impl["enumerate_runtime"](runtime):
            api["protect"](path,owner,sid,spare,(0x1200A9,0x1200A9))
        commands = {"systemCmd":(Path(os.environ["SystemRoot"])/"System32"/"cmd.exe",["/d","/c","exit","37"]),
                    "privatePython":(runtime/"python.exe",["-I","-S","-B","-c","import json,ctypes; raise SystemExit(37)"])}
        for name,(exe,args) in commands.items():
            direct = subprocess.run([str(exe),*args],cwd=work,capture_output=True,timeout=12,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            report.append({"profile":"ordinary","desktop":"default","image":name,
                           "status":{"probeReached":direct.returncode==37,"exitCode":direct.returncode}})
        for mode,names in (("privilegesDisabled",set()),("priorRoleList",shared),("roleListPlusLogonSid",shared|{login})):
            with restricted(names) as token:
                if names:
                    role_checks[mode] = check_namespace(token,names,runtime,unrelated)
                desktops = [("default",None),("explicitCurrent",desktop)] if names else [("default",None)]
                for label,desk in desktops:
                    for name,(exe,args) in commands.items():
                        status = process_case(token,names,exe,args,work,desk)
                        report.append({"profile":mode,"desktop":label,"image":name,"status":status})
        if role_checks["priorRoleList"]!=role_checks["roleListPlusLogonSid"]:
            raise ValueError("Logon SID changed private namespace results")
        allow = {"readExe","readExecuteExe","readStdlib"}
        if any(code!=(0 if key in allow else 5) for key,code in role_checks["priorRoleList"].items()):
            raise ValueError("Private namespace control regressed")
        impl["verify_runtime"](runtime,manifest)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        writer.write(json.dumps({"schema":plan["schema"],"protocolSha256":authority,"currentDesktop":desktop,
                                 "existingLogonSidVerified":True,"roleNamespaceChecks":role_checks,"cases":report,
                                 "productionQualified":False,"scmQualified":False,"nativeExecutions":0,"signatures":0},
                                sort_keys=True,indent=2,allow_nan=False)+"\n")


main(Path(sys.argv[1]))

