"""Verify retained private Python runtime objects in an isolated Windows fixture."""
import ast
from contextlib import ExitStack, contextmanager
import ctypes
from hashlib import file_digest,sha256
import json
import msvcrt
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
from queue import Empty, Queue
from threading import Thread


ROOT = Path(__file__).parent
PLAN_PIN = "73bea5442f1b602632d91c033350b5e877756d5bd71e4e016ac09a1114c40770"
INSTALLED = Path(r"C:\Program Files\DSG-MARS-v12-Signer\python")
ADAPTER = Path("O:/BKL046-API-probe-R4-Custodia-Avvio-R18-20261208/release_custody.py")
WORKER = Path("O:/BKL046-R18-R2-Custodia-Registro-Consumo-20261209/collauda.py")
SAMPLE = ("python.exe","python312.dll","DLLs/_ctypes.pyd","DLLs/libffi-8.dll","Lib/json/__init__.py")


def exact(path,wanted):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def dump(path,obj):
    with path.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(obj,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


PLAN = json.loads(exact(ROOT/"protocollo.json",PLAN_PIN))


def roster(root):
    listing = []
    for path in sorted(root.rglob("*")):
        info = path.lstat()
        if info.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("Unexpected reparse object")
        leaf = path.relative_to(root).as_posix()
        if stat.S_ISDIR(info.st_mode):
            listing.append((leaf,True))
        elif stat.S_ISREG(info.st_mode) and info.st_nlink==1:
            listing.append((leaf,False))
        else:
            raise ValueError("Unexpected file type or link count")
    return listing


def build_inventory():
    if sha256((INSTALLED/"python.exe").read_bytes()).hexdigest()!=PLAN["pythonImageSha256"]:
        raise ValueError("Unexpected interpreter")
    result = {"protocolSha256":PLAN_PIN,"directories":[],"files":{}}
    for leaf,is_dir in roster(INSTALLED):
        if is_dir:
            result["directories"].append(leaf)
            continue
        path = INSTALLED/leaf
        with path.open("rb") as f:
            result["files"][leaf] = {"sha256":file_digest(f,"sha256").hexdigest(),"bytes":f.tell()}
    return result


@contextmanager
def retained(root,inventory,ns):
    manifest_dirs = set(inventory["directories"])
    manifest_files = set(inventory["files"])
    current = roster(root)
    if {p for p,d in current if d}!=manifest_dirs or {p for p,d in current if not d}!=manifest_files:
        raise ValueError("RUNTIME_ROSTER")
    api = ns["WindowsFiles"]()
    with ExitStack() as stack:
        for folder in reversed(root.parents):
            stack.enter_context(api.directory(folder))
        stack.enter_context(api.directory(root))
        for leaf in sorted(manifest_dirs):
            stack.enter_context(api.directory(root/leaf))
        handles = {}
        for leaf,expected in sorted(inventory["files"].items()):
            handle = api.open(root/leaf,0x80000000,1,0)
            try:
                info = api.info(handle,1,ns["StandardInfo"])
                attr = api.info(handle,0,ns["BasicInfo"]).attributes
                if attr&0x410 or info.directory or info.delete_pending or info.links!=1 or info.size!=expected["bytes"]:
                    raise ValueError("RUNTIME_FILE_OBJECT:"+leaf)
                fd = msvcrt.open_osfhandle(handle,os.O_RDONLY|os.O_BINARY)
            except BaseException:
                api.close_handle(handle)
                raise
            f = stack.enter_context(os.fdopen(fd,"rb"))
            if file_digest(f,"sha256").hexdigest()!=expected["sha256"]:
                raise ValueError("RUNTIME_FILE_DIGEST:"+leaf)
            os.set_handle_inheritable(handle,True)
            volume,fileid = api.identity(handle)
            handles[leaf] = (handle,str(volume),fileid.hex())
        if roster(root)!=current:
            raise ValueError("RUNTIME_ROSTER_CHANGED")
        yield handles


CHILD = r"""
import json, os, sys
from pathlib import Path
import ctypes as ct
from ctypes import wintypes as w
root = Path(sys.executable).parent.resolve()
command = json.loads(sys.stdin.readline())
exec(compile(command["adapter"],"<verified NTFS adapter>","exec"))
exec(compile(command["imports"],"<verified worker imports>","exec"))
api = WindowsFiles()
for name,(handle,volume,fileid) in command["handles"].items():
    actual_volume,actual_fileid = api.identity(handle)
    if (str(actual_volume),actual_fileid.hex())!=(volume,fileid):
        raise ValueError("Inherited handle differs")
for entry in sys.path:
    if not Path(entry).resolve().is_relative_to(root):
        raise ValueError("Outside Python import path")
private = {}
foreign = []
for name,module in sorted(sys.modules.items()):
    origin = getattr(module,"__file__",None)
    if not origin or origin.startswith("<"):
        continue
    path = Path(origin).resolve()
    if path.is_relative_to(root):
        private[name] = path.relative_to(root).as_posix()
    else:
        foreign.append(name)
kernel = ct.WinDLL("kernel32",use_last_error=True)
kernel.GetCurrentProcess.restype = w.HANDLE
process = kernel.GetCurrentProcess()
enum = kernel.K32EnumProcessModules
enum.argtypes = [w.HANDLE,ct.POINTER(w.HMODULE),w.DWORD,ct.POINTER(w.DWORD)]
enum.restype = w.BOOL
get_path = kernel.K32GetModuleFileNameExW
get_path.argtypes = [w.HANDLE,w.HMODULE,w.LPWSTR,w.DWORD]
get_path.restype = w.DWORD
modules = (w.HMODULE*512)()
used = w.DWORD()
if not enum(process,modules,ct.sizeof(modules),ct.byref(used)) or used.value>ct.sizeof(modules):
    raise ct.WinError(ct.get_last_error())
native_private = []
native_system = []
unclassified = []
windows = Path(os.environ["SystemRoot"]).resolve()
for h in modules[:used.value//ct.sizeof(w.HMODULE)]:
    path_buffer = ct.create_unicode_buffer(32768)
    count = get_path(process,h,path_buffer,len(path_buffer))
    if not count or count>=len(path_buffer):
        raise ct.WinError(ct.get_last_error())
    path = Path(path_buffer.value).resolve()
    if path.is_relative_to(root):
        native_private.append(path.relative_to(root).as_posix())
    elif path.is_relative_to(windows):
        native_system.append(path.relative_to(windows).as_posix())
    else:
        unclassified.append(path.name)
print(json.dumps({"heldIdentitiesVerified":len(command["handles"]),"privateImports":private,
                  "foreignImports":foreign,"privateImages":sorted(native_private),
                  "systemImages":sorted(native_system),"otherImages":sorted(unclassified),
                  "isolation":sys.flags.isolated==1 and sys.flags.no_site==1 and sys.flags.dont_write_bytecode==1}),
      flush=True)
if sys.stdin.readline()!="release\n":
    raise ValueError("Missing test release")
"""


def attempt(api,path,access):
    try:
        h = api.open(path,access,7,0)
    except OSError as err:
        return err.winerror
    api.close_handle(h)
    return 0


def run_test(runtime,inventory,adapter,imports,foreign):
    ns = {"__name__":"read_only_runtime_adapter"}
    exec(compile(adapter,"<verified NTFS adapter>","exec"),ns)
    api = ns["WindowsFiles"]()
    with ExitStack() as lifecycle:
        holds = ExitStack()
        lifecycle.callback(holds.close)
        handles = holds.enter_context(retained(runtime,inventory,ns))
        startup = subprocess.STARTUPINFO()
        startup.lpAttributeList = {"handle_list":[row[0] for row in handles.values()]}
        env = dict(os.environ,PYTHONPATH=str(foreign))
        p = subprocess.Popen([str(runtime/"python.exe"),"-I","-S","-B","-c",CHILD],
                             stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                             startupinfo=startup,close_fds=True,env=env,cwd=foreign,text=True,
                             encoding="utf-8",creationflags=subprocess.CREATE_NO_WINDOW)
        lifecycle.callback(p.communicate,timeout=10)
        lifecycle.callback(lambda: p.kill() if p.poll() is None else None)
        p.stdin.write(json.dumps({"adapter":adapter,"imports":imports,"handles":handles})+"\n")
        p.stdin.flush()
        ready = Queue(maxsize=1)
        Thread(target=lambda: ready.put(p.stdout.readline()),daemon=True).start()
        try:
            raw = ready.get(timeout=15)
        except Empty as err:
            raise ValueError("Worker handshake timed out") from err
        if not raw:
            raise ValueError("Worker handshake ended without a receipt")
        child = json.loads(raw)
        if child["heldIdentitiesVerified"]!=len(handles) or not child["isolation"]:
            raise ValueError("Worker identity or isolated flags differ")
        allowed = set(inventory["files"])
        if (set(child["privateImports"].values())|set(child["privateImages"]))-allowed or child["foreignImports"]:
            raise ValueError("Unpinned private module")
        def probes():
            return {leaf:{"write":attempt(api,runtime/leaf,0x40000000),
                          "delete":attempt(api,runtime/leaf,0x10000)} for leaf in SAMPLE}

        before = probes()
        holds.close()
        if p.poll() is not None:
            raise ValueError("Worker exited during custody transition")
        after = probes()
        if before!=after or any(code!=32 for operations in after.values() for code in operations.values()):
            raise ValueError("File write or delete is not blocked through child custody")
        extra = runtime/"Lib"/"fixture-during-hold.txt"
        with extra.open("xb") as f:
            f.write(b"non-executable fixture marker")
        extra.unlink()
        out,err = p.communicate(input="release\n",timeout=10)
        if p.returncode!=0 or out or err:
            raise ValueError("Worker did not terminate cleanly: "+err)
    reopened = probes()
    if any(code!=0 for operations in reopened.values() for code in operations.values()):
        raise ValueError("Private files did not reopen after child exit")
    return {"worker":child,"whileLauncherHolds":before,"afterReleaseOfLauncherHandles":after,
           "afterChildExit":reopened,"newInertFileCreationSucceededWhileHeld":True}


def run_mode(inventory_pin,out):
    inventory = json.loads(exact(ROOT/"runtime.json",inventory_pin))
    if inventory["protocolSha256"]!=PLAN_PIN:
        raise ValueError("Inventory protocol differs")
    src = exact(ADAPTER,PLAN["ntfsAdapterSha256"]).decode("ascii")
    adapter = src[:src.index("class ReleaseRecords:")]
    text = exact(WORKER,PLAN["workerSourceSha256"]).decode("utf-8")
    syntax = ast.parse(text)
    imports = "\n".join(ast.get_source_segment(text,node) for node in syntax.body
                        if isinstance(node,(ast.Import,ast.ImportFrom)))
    if not imports or "ctypes" not in imports:
        raise ValueError("Worker import roster missing")
    ns = {"__name__":"read_only_runtime_adapter"}
    exec(compile(adapter,"<verified NTFS adapter>","exec"),ns)
    parent = Path(tempfile.gettempdir()).resolve()
    with tempfile.TemporaryDirectory(prefix="dsg-r18-runtime-hold-",dir=parent) as work:
        temporary = Path(work).resolve()
        if temporary.parent!=parent or not temporary.name.startswith("dsg-r18-runtime-hold-"):
            raise ValueError("Unexpected private fixture root")
        runtime = shutil.copytree(INSTALLED,temporary/"python")
        foreign = temporary/"foreign"
        foreign.mkdir()
        result = run_test(runtime,inventory,adapter,imports,foreign)
        extra = runtime/"Lib"/"fixture-extra.txt"
        extra.write_bytes(b"fixture")
        try:
            with retained(runtime,inventory,ns):
                raise ValueError("Fixture admitted an unlisted file")
        except ValueError as err:
            if str(err)!="RUNTIME_ROSTER":
                raise
        extra.unlink()
        target = runtime/"LICENSE.txt"
        original = target.read_bytes()
        target.unlink()
        try:
            with retained(runtime,inventory,ns):
                raise ValueError("Fixture admitted a missing file")
        except ValueError as err:
            if str(err)!="RUNTIME_ROSTER":
                raise
        target.write_bytes(bytes([original[0]^1])+original[1:])
        try:
            with retained(runtime,inventory,ns):
                raise ValueError("Fixture admitted a changed file")
        except ValueError as err:
            if str(err)!="RUNTIME_FILE_DIGEST:LICENSE.txt":
                raise
    dump(out,dict(schema=PLAN["schema"],inventorySha256=inventory_pin,privateFiles=len(inventory["files"]),
                  negativeCases=["extra-file","missing-file","changed-bytes"],result=result,
                  serviceIdentityQualified=False,workerOperationInvoked=False,signatures=0,
                  canonicalRegistryAccessed=False,admissionRequested=False,pixInsightStarted=False))


if __name__=="__main__":
    if sys.argv[1]=="inventory":
        dump(Path(sys.argv[2]),build_inventory())
    else:
        run_mode(sys.argv[2],Path(sys.argv[3]))

