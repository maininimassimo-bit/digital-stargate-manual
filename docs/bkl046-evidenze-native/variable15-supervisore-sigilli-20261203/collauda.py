"""Exercise the inherited window/console ordering on real staged files and fake windows."""
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import types

kit, sample, work, output=map(Path,sys.argv[1:])
sys.path.insert(0,str(kit))
pin=lambda b:sha256(b).hexdigest()
def require(ok,reason):
    if not ok:
        raise RuntimeError(reason)

def module(name,**values):
    m=types.ModuleType(name)
    m.__dict__.update(values)
    sys.modules[name]=m

st={"live":True,"captures":0,"closes":0,"text":"","post_capture":lambda:None}
rid="51515151-5151-4151-9151-515151515151"
class Window:
    def __init__(self,original):
        self.identity={"pid":3210,"creationFiletime":"134400000010000000","session":2,"hwnd":4096}
    def verify_live(self):
        require(st["live"],"WINDOW_EXITED")
    def capture_bmp(self,timeout):
        st["captures"]+=1
        st["post_capture"]()
        return b"fixture-capture"
    def request_close_once(self):
        st["closes"]+=1
        st["live"]=False

class Original:
    def wait(self,timeout):
        delta=datetime.now(timezone.utc)-datetime(1601,1,1,tzinfo=timezone.utc)
        now=(delta.days*86400+delta.seconds)*10**7+delta.microseconds*10
        return dict(pid=3210,creationFiletime="134400000010000000",exited=True,
                    exitCode=0,observationExpired=False,exitFiletime=now)

def title(hwnd,buffer,size):
    buffer.value="CFA proof"
    return len(buffer.value)

def read_owned_text(ui,title):
    return ui.window_snapshot(lambda x:x==title),[st["text"]]

module("capture_worker",BoundedOwnedWindow=Window)
module("owned_window",get_title=title)
module("owned_console",read_owned_text=read_owned_text)
module("window_identity",require=require,Windows=lambda:types.SimpleNamespace(
    u=types.SimpleNamespace(IsWindow=lambda _handle:st["live"])))

from supervisor_ui import IgapsWindow
from terminal_console import BoundConsole
from verifica_evidenza import Variable15Evidence

files=("binding.json","diagnostics.json","diagnostics-seal.json","numerical-seal.json","numerical/uscite.bin")
def exercise(case):
    target=work/case/rid
    (target/"numerical").mkdir(parents=True)
    for name in files:
        shutil.copyfile(sample/name,target/name)
    def read(name):
        return (target/name).read_bytes()
    ctx={k:v for k,v in json.loads(read("binding.json")).items() if k in
         ("requestId","reservation","subjectSha256","admissionBindingSha256")}
    ctx.update(storageBindingSha256=pin(read("binding.json")),sealSha256=pin(read("numerical-seal.json")),
               inventorySha256=pin(read("numerical/uscite.bin")),diagnosticSha256=pin(read("diagnostics.json")),
               diagnosticSealSha256=pin(read("diagnostics-seal.json")),
               storageDirectoryIdentity=list(Variable15Evidence.identity(target)),
               process=dict(pid=3210,creationFiletime="134400000010000000",sessionId=2,windowId="0x1000"))
    evidence=Variable15Evidence(target,ctx)
    marker="DSG_BKL046_VARIABLE15_TERMINAL_V1 "+" ".join(ctx[k] for k in (
        "requestId","reservation","subjectSha256","admissionBindingSha256","inventorySha256"))
    st.update(live=True,captures=0,closes=0,text=marker,post_capture=lambda:None)
    def modify(name):
        target.joinpath(name).write_bytes(read(name)+b" ")
    ui=IgapsWindow(Original(),ctx,evidence)
    console=BoundConsole(ui,ctx)
    if case=="wrongMarker":
        st["text"]=marker[:-1]+"g"
    if case=="duplicate":
        st["text"]=marker+"\n"+marker
    if case=="changedPayload":
        modify("numerical/uscite.bin")
    if case=="duringCapture":
        st["post_capture"]=lambda:modify("diagnostics-seal.json")
    try:
        cap=console.capture()
        if case=="beforeClose":
            modify("diagnostics.json")
        closed=console.close()
        assert case=="success" and closed["sameHandle"] and closed["code"]==0 and cap["frame"]
    except (RuntimeError,AssertionError) as exc:
        assert case!="success"
        assert st["closes"]==0
        return dict(case=case,refused=True,captures=st["captures"],closes=0,reason=str(exc))
    return dict(case=case,refused=False,captures=st["captures"],closes=st["closes"])
result=[exercise(case) for case in ("success","wrongMarker","duplicate","changedPayload","duringCapture","beforeClose")]
assert [r["captures"] for r in result]==[1,0,0,0,1,1]
with output.open("x",encoding="utf-8",newline="\n") as f:
    json.dump(dict(results=result,windowSimulated=True,nativeExecutions=0,canonicalRegistryAccessed=False),f,
              sort_keys=True,indent=2)
    f.write("\n")
