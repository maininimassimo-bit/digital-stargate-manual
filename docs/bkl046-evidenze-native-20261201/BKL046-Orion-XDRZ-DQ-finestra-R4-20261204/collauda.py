from base64 import b64encode
from contextlib import ExitStack
import ctypes as c
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess as sp
import sys
import tempfile
import time
from types import ModuleType,SimpleNamespace
from uuid import uuid4

HERE=Path(__file__).parent
GUI="4fc64a0a08731d8e42f343b651e1f87a9e7bf97ca0ad2c2202f7975410848fec"
CORE="d0f78857d70990949c424cec0653ff8f50e17735fd9156a473b5a32e42e32d89"
WINDOWS=Path("O:/BKL046-Drizzle-fase-B-supervisore-v1")
WINDOW_PINS={
    "window_identity":"d72fbd41e026c6e6a4f8a446463f226ef71c05c867dffb59e87b7dfd4a13ad12",
    "native_identity":"fe483b726bf092f9b809bb9a8cc000ac253dbcb3e28560c8643d0029c4bfcc97",
    "window_actions":"ed48458ccdc5243c99910904e270ab49ec7903d3c6c13bc94583393a59bcada8",
}
POWERSHELL=Path(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
SHELL_PIN="d8f182560210d43baaf767d482ad1dc1207372522e91413b9d5e515a875e552d"


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok,message):
    if not ok:
        raise ValueError(message)


def pinned(path,wanted):
    raw=path.read_bytes()
    need(digest(raw)==wanted,"PIN:"+path.name)
    return raw


def json_line(value):
    return (json.dumps(value,indent=2,allow_nan=False)+"\n").encode()


def store(folder,name,raw):
    path=folder/name
    with path.open("xb") as f:
        f.write(raw)
    need(path.read_bytes()==raw,"ARCHIVE_REREAD:"+name)
    return {"bytes":len(raw),"sha256":digest(raw)}


def prepared_windows():
    for name,pin in WINDOW_PINS.items():
        path=WINDOWS/(name+".py")
        module=ModuleType(name)
        module.__file__=str(path)
        sys.modules[name]=module
        exec(compile(pinned(path,pin),str(path),"exec"),module.__dict__)
    from native_identity import OriginalHandleWitness
    from window_actions import OwnedWindow
    from window_identity import Windows
    return OriginalHandleWitness,OwnedWindow,Windows


def console(api,window):
    hwnd=window._same()
    u=api.u
    callback=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    u.EnumChildWindows.argtypes=[w.HWND,callback,w.LPARAM]
    u.EnumChildWindows.restype=w.BOOL
    u.GetClassNameW.argtypes=[w.HWND,w.LPWSTR,c.c_int]
    u.GetClassNameW.restype=c.c_int
    u.SendMessageTimeoutW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM,w.UINT,w.UINT,c.POINTER(c.c_size_t)]
    u.SendMessageTimeoutW.restype=c.c_ssize_t
    children=[]
    @callback
    def add(child,_):
        buffer=c.create_unicode_buffer(256)
        if u.GetClassNameW(child,buffer,len(buffer))>0 and ".EDIT." in buffer.value.upper():
            children.append(int(child))
        return True
    u.EnumChildWindows(hwnd,add,0)
    need(len(children)==1,"AMBIGUOUS_CONSOLE")
    child=children[0]
    need(api.owner(child)[0]==window.identity["pid"],"FOREIGN_CONSOLE")
    msg=c.create_unicode_buffer(8192)
    result=c.c_size_t()
    need(u.SendMessageTimeoutW(child,0x000D,len(msg),c.addressof(msg),0x2,1000,c.byref(result)),
         "CONSOLE_TIMEOUT")
    need(0<result.value<len(msg)-1 and window._same()==hwnd,"CONSOLE_CHANGED")
    return msg.value.replace("\r\n","\n")


def focus():
    u=c.WinDLL("user32",use_last_error=True)
    u.GetForegroundWindow.restype=w.HWND
    u.GetCursorPos.argtypes=[c.POINTER(w.POINT)]
    u.GetCursorPos.restype=w.BOOL
    point=w.POINT()
    need(u.GetCursorPos(c.byref(point)),"CURSOR_POSITION_UNAVAILABLE")
    return u.GetForegroundWindow(),point.x,point.y


def stop_fixture(child,path):
    if child.poll() is None:
        path.touch()
        try:
            child.wait(timeout=8)
        except sp.TimeoutExpired:
            child.terminate()
            child.wait(timeout=5)


def launch_window(core,stack,folder,gui):
    folder.mkdir()
    paths={name:folder/file for name,file in (("MarkerPath","marker.txt"),("StopPath","stop"),
                                              ("ReadyPath","hwnd.txt"))}
    def quote(path):
        return "'"+str(path).replace("'","''")+"'"
    payload="& {\n"+gui+"\n} "+" ".join("-"+key+" "+quote(path) for key,path in paths.items())
    exe=sp.Popen([str(POWERSHELL),"-NoProfile","-NonInteractive","-EncodedCommand",
                  b64encode(payload.encode("utf-16-le")).decode()],
                 stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.PIPE,creationflags=sp.CREATE_NO_WINDOW)
    stack.enter_context(exe)
    stack.callback(stop_fixture,exe,paths["StopPath"])
    limit=time.monotonic()+12
    while time.monotonic()<limit:
        if exe.poll() is not None:
            raise ValueError(exe.stderr.read().decode(errors="replace")[-2000:] or "WITNESS_EXITED")
        try:
            handle=int(paths["ReadyPath"].read_text(encoding="ascii"))
            if handle>0:
                return exe,paths,handle
        except (FileNotFoundError,ValueError):
            pass
        time.sleep(.025)
    raise ValueError("WITNESS_NOT_READY")


def expected_marker(scope):
    return "DSG_XDRZ_DQ_REPLICA "+scope["request"]+" "+scope["reservation"]+"\n"+\
        scope["planSha256"]+"\n"+scope["receiptSha256"]


def wait_marker(api,window,expected):
    deadline=time.monotonic()+4
    while time.monotonic()<deadline:
        val=console(api,window)
        if val.startswith("DSG_XDRZ_DQ_REPLICA "):
            need(val==expected,"WINDOW_RECEIPT_MARKER_SCOPE")
            return val
        time.sleep(.03)
    raise ValueError("WINDOW_RECEIPT_MARKER_TIMEOUT")


def scenario(core,windows,helper,cfg,case,archive_receipt):
    scratch,code,node,archive=cfg
    bridge=archive/"BKL046-Orion-XDRZ-DQ-PJSR-20261204"
    fixtures=archive/"BKL046-Orion-XDRZ-DQ-monocromatico-20261204"
    py=[sys.executable,"-I","-S","-B"]
    Original,Owned,Windows=windows
    gui=pinned(HERE/"finestra.ps1",GUI).decode("ascii")
    archive_receipt.mkdir()
    with tempfile.TemporaryDirectory(prefix="BKL046-XDRZ-R4-",dir=scratch) as name,ExitStack() as stack:
        work=Path(name)
        state=work/"state-replica"
        stage=work/"stage"
        product=work/"product"
        product.mkdir()
        plan=core["external"]([*py,bridge/"prepara.py","stage",fixtures/"xdrz-maschera.zip",stage])
        guard=stack.enter_context(sp.Popen([*py,"-c",core["ENTRY"],str(code),str(state),core["OP"]],
                                          stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE))
        stack.callback(core["cleanup"],guard)
        ready=core["wait_record"](guard)
        need(ready["status"]=="LEASE_READY","WRONG_R4_READY")
        reservation=ready["reservation"]
        initial=core["live_record"](state,guard,reservation)
        before_focus=focus()
        child,paths,hwnd=launch_window(core,stack,work/"original",gui)
        observer=Original(SimpleNamespace(child=child))
        api=Windows()
        owned=Owned(observer)
        need(owned.identity["hwnd"]==hwnd,"ORIGINAL_READY_WINDOW")
        other,foreign_paths,other_hwnd=launch_window(core,stack,work/"decoy",gui)
        foreign=Owned(Original(SimpleNamespace(child=other)))
        need(owned._same()!=foreign._same() and foreign.identity["pid"]!=owned.identity["pid"],"DECOY_NOT_DISTINCT")
        scope=dict(observer.identity,request=str(uuid4()),reservation=reservation,planSha256=plan["planSha256"])
        core["cmd"](guard,dict(command="BIND_ORIGINAL",**observer.identity))
        proof=core["wait_record"](guard)
        need(proof==dict(observer.identity,status="ORIGINAL_BOUND",callerPid=os.getpid()),"R4_ORIGINAL_ACK")
        need(core["live_record"](state,guard,reservation,observer.identity)==initial,"CHANGED_ACTIVE")
        core["external"]([node,bridge/"simula.cjs",stage,fixtures/"riscontro.json",product])
        evidence=product/"detector.json"
        files=[(stage,n) for n in ("plan.json","entry.js",*plan["files"])]
        files.append((product,"detector.json"))
        contents=core["held_files"](helper,stack,stage,product,files)
        scope["receiptSha256"]=digest(contents["detector.json"])
        receipt=core["external"]([*py,bridge/"prepara.py","validate",fixtures/"xdrz-maschera.zip",stage,
                                 fixtures/"valuta.py",evidence,plan["planSha256"]])
        need(receipt["result"]=="detector" and receipt["productionAuthorized"] is False,"NUMERIC_SIMULATION")
        marker=expected_marker(scope)
        foreign_paths["MarkerPath"].write_text(expected_marker(dict(scope,request=str(uuid4()))),encoding="ascii")
        source_scope=scope if case=="positive" else dict(scope,request=str(uuid4()))
        paths["MarkerPath"].write_text(expected_marker(source_scope),encoding="ascii")
        saved={}
        if case!="positive":
            try:
                wait_marker(api,owned,marker)
            except ValueError as exc:
                need(str(exc)=="WINDOW_RECEIPT_MARKER_SCOPE","WRONG_NEGATIVE_REASON")
            else:
                raise ValueError("FOREIGN_MARKER_ACCEPTED")
            need(child.poll() is None and owned._same()==hwnd,"NEGATIVE_CLOSED_WINDOW")
            guard.stdin.close()
            need(guard.wait(timeout=10)!=0,"NEGATIVE_GUARD_RELEASED")
            need(core["live_record"](state,guard,reservation,observer.identity)==initial and
                 not (state/f"{reservation}-released.json").exists(),"NEGATIVE_RESERVATION_CHANGED")
            return dict(case=case,foreignMarkerRejected=True,closeSent=False,reservationRetained=True)
        text=wait_marker(api,owned,marker)
        frame=owned.capture_bmp()
        need(console(api,owned)==text and owned._same()==hwnd,"WITNESS_CHANGED_DURING_CAPTURE")
        need(frame[:2]==b"BM" and len(frame)>54,"CAPTURE_NOT_BMP")
        width,height=struct.unpack_from("<ii",frame,18)
        need(width>0 and height!=0 and len(set(frame[54:]))>10,"CAPTURE_INSUFFICIENT")
        saved["frame.bmp"]=store(archive_receipt,"frame.bmp",frame)
        saved["console.txt"]=store(archive_receipt,"console.txt",text.encode())
        saved["receipt.json"]=store(archive_receipt,"receipt.json",contents["detector.json"])
        need(console(api,owned)==text and evidence.read_bytes()==contents["detector.json"],"WITNESS_CHANGED_BEFORE_CLOSE")
        owned.request_close_once()
        need(child.wait(timeout=10)==0,"WITNESS_CONTROLLED_EXIT")
        exit_facts=observer._facts()
        need(exit_facts["exited"] is True and exit_facts["exitCode"]==0 and
             not api.u.IsWindow(hwnd) and foreign._same()==other_hwnd,"ORIGINAL_EXIT_OR_FOREIGN_WINDOW")
        core["cmd"](guard,dict(command="RELEASE"))
        need(core["wait_record"](guard)=={"status":"LEASE_RELEASED"} and guard.wait(timeout=10)==0,
             "R4_RELEASE_AFTER_OWNED_EXIT")
        released=(state/f"{reservation}-released.json").read_bytes()
        row=json.loads(released)
        need(row["reservation"]==reservation and row["operation"]==core["OP"] and
             row["parentExitCode"]==0 and not (state/"active.json").exists(),"WRONG_R4_RELEASE")
        saved["release.json"]=store(archive_receipt,"release.json",released)
        after_focus=focus()
        details=dict(scope=scope,window=owned.identity,exit=exit_facts,fileChecks=saved,
                     framePixels=[width,abs(height)],foregroundSampleBeforeAfterEqual=before_focus[0]==after_focus[0],
                     cursorSampleBeforeAfterEqual=before_focus[1:]==after_focus[1:],foreignWindowSurvived=True)
        store(archive_receipt,"custodia.json",json_line(details))
        return dict(case=case,originalWindowCaptured=True,receiptMarkerMatched=True,normalExitOnOriginalHandle=True,
                    foreignWindowSurvived=True,reservationReleasedAfterExit=True)


def main():
    scratch,code,node,archive,output=map(Path,sys.argv[1:])
    need(scratch.drive=="O:" and scratch.resolve(strict=True)==scratch,"NOT_LOCAL_REPLICA")
    core_path=archive/"BKL046-Orion-XDRZ-DQ-R4-replica-20261204"/"collauda.py"
    core={"__file__":str(core_path)}
    exec(compile(pinned(core_path,CORE),str(core_path),"exec"),core)
    pinned(code,core["GUARD"])
    pinned(node,core["NODE"])
    pinned(Path(sys.executable),core["PYTHON"])
    pinned(POWERSHELL,SHELL_PIN)
    bridge=archive/"BKL046-Orion-XDRZ-DQ-PJSR-20261204"
    fixture=archive/"BKL046-Orion-XDRZ-DQ-monocromatico-20261204"
    pinned(bridge/"prepara.py",core["PREP"])
    pinned(bridge/"simula.cjs","e7cdae172ec326c762c548748f653cf9a0109130c5b229fbbefdceec5759f30d")
    pinned(fixture/"riscontro.json",core["ORACLE"])
    helper={}
    helper_path=archive/"BKL046-MARS-v12-custodia-testimone-20261204"/"custodia.py"
    exec(compile(pinned(helper_path,core["PIN_CUSTODY"]),str(helper_path),"exec"),helper)
    windows=prepared_windows()
    before=core["canonical_inputs"](code.parent/"state")
    evidence=output.parent/(output.stem+"-custodia")
    evidence.mkdir()
    runs=[]
    for rep in (1,2):
        section=evidence/str(rep)
        section.mkdir()
        runs.append([scenario(core,windows,helper,(scratch,code,node,archive),case,section/case)
                     for case in ("positive","foreign_marker")])
    need(runs[0]==runs[1] and before==core["canonical_inputs"](code.parent/"state"),"REPLICA_OR_CANONICAL_STATE_CHANGED")
    report=dict(schema="BKL046_XDRZ_DQ_GUI_REPLICA_V1",runsIdentical=True,cases=runs[0],
                scope="WinForms real window and Node numerical simulation; isolated R4, no actual PJSR execution",
                canonicalRecordsByteIdentical=True,canonicalAdmission=False,nativeExecutions=0)
    store(output.parent,output.name,json_line(report))


if __name__=="__main__":
    main()

