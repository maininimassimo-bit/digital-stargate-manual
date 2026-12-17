"""For the fixture, run the exact signer with an inherited no-share NTFS lock."""
from contextlib import ExitStack, contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import file_digest,sha256
import json
import msvcrt
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
NODE=Path(r"C:\Program Files\DSG-MARS-v12-Signer\node.exe")
NODE_PIN="b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"
PYTHON=Path(r"C:\Program Files\DSG-MARS-v12-Signer\python\python.exe")
PYTHON_PIN="c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"
WORKER_PIN="84950eaeb73e58086f1bf24160f0f67a4a00b03d9e4e26710d9a4d6a1db23d93"
FILES=Path("O:/BKL046-API-probe-R4-Custodia-Avvio-R18-20261208/release_custody.py")
FILES_PIN="4445af66551a9986cc6cf50af049b63519e9f2fdea2a7054b032e77e553750cd"


def exact(path,pin):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def adapter():
    ns={"__name__":"fixture_only"}
    exec(compile(exact(FILES,FILES_PIN),str(FILES),"exec"),ns)
    return ns,ns["WindowsFiles"]()


def identity(api,handle):
    volume,ids=api.identity(handle)
    return str(volume),ids.hex()


def pin(root):
    _,api=adapter()
    handle=api.open(root/"rq.lock",0xC0000000,0,0)
    try:
        return identity(api,handle)
    finally:
        api.close_handle(handle)


@contextmanager
def shared_with_worker(api,handle,*,same_access=False):
    dll=ct.WinDLL("kernel32",use_last_error=True)
    current=dll.GetCurrentProcess
    current.restype=w.HANDLE
    duplicate=dll.DuplicateHandle
    duplicate.argtypes=[w.HANDLE,w.HANDLE,w.HANDLE,ct.POINTER(w.HANDLE),w.DWORD,w.BOOL,w.DWORD]
    duplicate.restype=w.BOOL
    target=w.HANDLE()
    access,options=(0,2) if same_access else (0x100081,0)
    if not duplicate(current(),handle,current(),ct.byref(target),access,True,options):
        raise ct.WinError(ct.get_last_error())
    try:
        yield target.value
    finally:
        api.close_handle(target)


@contextmanager
def runtime_holds():
    if Path(sys.executable).absolute()!=PYTHON:
        raise ValueError("Unexpected qualification runtime")
    scope,api=adapter()
    with ExitStack() as stack:
        parents=[stack.enter_context(api.directory(p)) for p in reversed(PYTHON.parents)]
        handle=api.open(PYTHON,0x80000000,1,0)
        try:
            attributes=api.info(handle,0,scope["BasicInfo"]).attributes
            if attributes&0x410:
                raise ValueError("Unexpected runtime image object")
            fd=msvcrt.open_osfhandle(handle,os.O_RDONLY|os.O_BINARY)
        except BaseException:
            api.close_handle(handle)
            raise
        with os.fdopen(fd,"rb") as file:
            if file_digest(file,"sha256").hexdigest()!=PYTHON_PIN:
                raise ValueError("The held runtime image differs")
            yield tuple(parents)+(msvcrt.get_osfhandle(file.fileno()),)


def send_launch_frame(process, mode, root, anchor, identity):
    helper = ROOT/"process-time.py"
    process_time = {"__name__":"guard_process_time"}
    exec(compile(exact(helper,"e4f8f4f63a48ee6c5c95ebaaef13fb1578e06e786675832ff016378e4263e0f2"),str(helper),"exec"),process_time)
    with process.stdin as pipe:
        if mode == "missing-launch":
            return
        created = process_time["creation_filetime"](int(process._handle))
        frame = dict(protocol="DSG_R18_RQ_SIGNED_LAUNCH_FIXTURE_V1",
                     creationFiletime=str(created - (mode=="wrong-launch-created")),
                     pid=process.pid + (mode=="wrong-launch-pid"),
                     contextSha256="0"*64 if mode=="wrong-launch-context" else anchor,
                     volume=identity[0],fileId=identity[1])
        code=exact(ROOT/"custodia-avvio.cjs","6457c5f86eb1d9fb0b54d4da2da0ccb35bd575f82b1c216c731c92c1063bbb4a").decode("ascii")
        fault=mode if mode in {"altered-launch-signature","foreign-launch-key"} else ""
        signed=subprocess.run([str(NODE),"-e",code,"custody-sign",str(root),fault],
                              input=json.dumps(frame,sort_keys=True,separators=(",",":")).encode("ascii"),
                              capture_output=True,check=True,timeout=8)
        pipe.write(signed.stdout)


def run(root,mode,expected,anchor,*,inherit=True):
    exact(NODE,NODE_PIN)
    source=exact(ROOT/"firmatario-fixture.cjs",WORKER_PIN).decode("ascii")
    ns,api=adapter()
    with api.directory(root), runtime_holds() as runtime:
        try:
            handle=api.open(root/"rq.lock",0xC0000000,0,0)
        except OSError as error:
            if error.winerror!=32:
                raise
            print('{"status":"BUSY","win32":32}',flush=True)
            return
        try:
            properties=api.info(handle,0,ns["BasicInfo"]).attributes
            if identity(api,handle)!=expected or properties & 0x410:
                raise ValueError("Unexpected lock file")
            startupinfo=subprocess.STARTUPINFO()
            argv=[str(NODE),"-e",source,mode,str(root),str(ROOT),anchor]
            if not inherit:
                raise ValueError("Replica requires inheritance")
            with ExitStack() as stack:
                inheriting = handle
                if mode == "wrong-witness-object":
                    inheriting = api.open(root/"decoy.lock", 0xC0000000, 0, 0)
                    stack.callback(api.close_handle, inheriting)
                inherit_identity = identity(api,inheriting)
                with ExitStack() as inherit_stack:
                    inheritable=inherit_stack.enter_context(shared_with_worker(api,inheriting))
                    runtime_dups=[inherit_stack.enter_context(shared_with_worker(api,h,same_access=True)) for h in runtime]
                    startupinfo.lpAttributeList={"handle_list":[inheritable,*runtime_dups]}
                    process=subprocess.Popen(argv+[str(inheritable),*inherit_identity,sys.executable,json.dumps(runtime_dups)],
                                             startupinfo=startupinfo,close_fds=True,stdin=subprocess.PIPE)
                try:
                    send_launch_frame(process, mode, root, anchor, inherit_identity)
                    code=process.wait(timeout=20)
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.wait(timeout=5)
            if code!=0:
                raise ValueError(f"Replica signer exit {code}")
        finally:
            api.close_handle(handle)


if __name__=="__main__":
    if os.environ.get("COMPUTERNAME","").upper()!="DSG-SHARED":
        raise SystemExit("Require the qualification VM")
    mode, location, volume, file_id, inheritance, anchor=sys.argv[1:]
    root=Path(location).resolve(strict=True)
    if root.parent!=ROOT or not root.name.startswith("replica-") or mode not in {"held","issue","before-sign","after-sign","wrong-witness-parent","wrong-witness-lock","wrong-witness-decision","wrong-witness-object","linked-witness-lock","wrong-launch-created","wrong-launch-pid","missing-launch","altered-launch-signature","foreign-launch-key","wrong-launch-context",
            "recovery-replaced-launch","recovery-changed-intent","recovery-truncated",
            "recovery-missing-local-after-sign","recovery-missing-local-after-publication",
            "recovery-missing-anchor","recovery-missing-provision","after-permit",
            "total-loss-with-spent","total-loss-without-spent","total-loss-recreated-ready",
            "after-journal","total-loss-restored-original-ready","total-loss-journal-torn",
            "journal-rollback-receipt-present"}:
        raise SystemExit("Require a bounded fixture")
    if inheritance not in {"inherit","omit"}:
        raise SystemExit("Unknown fixture control")
    run(root,mode,(volume,file_id),anchor,inherit=inheritance=="inherit")