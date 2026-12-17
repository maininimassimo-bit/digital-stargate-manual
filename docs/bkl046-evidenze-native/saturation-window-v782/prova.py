import base64
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic,sleep

base,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(base))
from native_parent import NativeParent
from terminal_console import PREFIX
from owned_window import OriginalChild,WindowCallback,bind,check,ui,wt
from win32_command_primitives import style

PS=Path(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
SOURCE=(base/"testimone.ps1").read_text()
TITLE="BKL-046 CAL9560 GUI witness"
BINDING=dict(requestId="10000000-1000-4000-9000-000000000001",
    reservation="20000000-2000-4000-9000-000000000001",subjectSha256="a"*64,
    admissionBindingSha256="b"*64,originalParent={"pid":73,"creationFiletime":"134400000010000001"})
MARK=PREFIX+" ".join([*(BINDING[k] for k in ("requestId","reservation","subjectSha256",
    "admissionBindingSha256")),"feb6a3517256de479188175d51228710489abbdcd1d7b0de9914a79c6445e383"])

def encode(value):
    return json.dumps(value,sort_keys=True,separators=(",",":")).encode()
def pin(raw):
    return sha256(raw).hexdigest()
def wait_for(checker):
    end=monotonic()+8
    while monotonic()<end:
        try:
            result=checker()
            if result is not None:return result
        except (RuntimeError, ValueError) as error:
            if str(error)!="ORIGINAL_WINDOW_NOT_UNIQUE":raise
        sleep(.04)
    raise ValueError("witness deadline")
def launch(journal, marker=MARK):
    code="& {\n"+SOURCE+"\n} -Title '"+TITLE+"' -Journal '"+str(journal)+"' -Marker '"+marker+"'"
    packet=base64.b64encode(code.encode("utf-16-le")).decode("ascii")
    child=OriginalChild()
    child.launch(PS,pin(PS.read_bytes()),["-NoProfile","-NonInteractive","-EncodedCommand",packet],no_console=True)
    return child
def control(window):
    scan=bind(ui,"EnumChildWindows",[wt.HWND,WindowCallback,wt.LPARAM],wt.BOOL)
    name=bind(ui,"GetClassNameW",[wt.HWND,wt.LPWSTR,ct.c_int],ct.c_int)
    ctl=bind(ui,"GetDlgCtrlID",[wt.HWND],ct.c_int)
    seen=[]
    @WindowCallback
    def add(hwnd,_):
        text=ct.create_unicode_buffer(256)
        if name(hwnd,text,len(text)) and text.value.startswith("WindowsForms10.EDIT.") and not style(hwnd,-16)&0x0800:
            seen.append(dict(hwnd=str(hwnd),className=text.value,controlId=ctl(hwnd)))
        return True
    scan(int(window["hwnd"]),add,0)
    assert len(seen)==1,seen
    return seen[0]
def close_fixture(child):
    if child and child.observe()["state"]=="RUNNING":
        window=child.window(lambda text:text==TITLE)
        post=bind(ui,"PostMessageW",[wt.HWND,wt.UINT,wt.WPARAM,wt.LPARAM],wt.BOOL)
        check(post(int(window["hwnd"]),0x10,0,0))
        done=wait_for(lambda:child.observe() if child.observe()["state"]=="EXITED" else None)
        assert done["exitCode"]==0

result={}
for mode in ("positive","leaseLost","closeDenied","foreignSubject","wrongMarker","wrongSeal"):
    case=out/mode
    case.mkdir()
    directory=case/BINDING["requestId"]
    directory.mkdir()
    journal=case/"command.txt"
    events=[]
    current=True
    def allow(action,payload):
        events.append(action)
        return (not(mode=="closeDenied" and action=="CLOSE") and
                payload["requestId"]==BINDING["requestId"] and payload["reservation"]==BINDING["reservation"])
    parent=NativeParent(directory,BINDING,lambda:BINDING if current else None,allow,lambda:launch(journal, MARK if mode!="wrongMarker" else MARK[:-1]+"0"))
    try:
        parent.start()
        identity=wait_for(lambda:parent.select(TITLE))
        window=parent.window()
        script=directory/"native.js"
        script.write_text("// test fixture does not execute this script\n",encoding="utf-8")
        ticket=directory/"ticket.json"
        ticket.write_text("fixture ticket",encoding="utf-8")
        intent=encode(dict(schema="BKL046_IGAPS_ONE_DISPATCH_V1",
            **{k:v for k,v in BINDING.items() if k!="originalParent"},
            ticketSha256=pin(ticket.read_bytes()),scriptPath=str(script),
            scriptSha256=pin(script.read_bytes()),original=identity))
        if mode=="foreignSubject":
            intent=encode(json.loads(intent)|{"subjectSha256":"0"*64})
        (directory/"dispatch-claim.json").write_bytes(intent)
        seal=encode(dict(schema="BKL046_SATURATION_NUMERICAL_SEAL_V1",cases=32,checks=160,apertureRefusals=2,
                         bindingSha256="d"*64,manifestSha256="feb6a3517256de479188175d51228710489abbdcd1d7b0de9914a79c6445e383"))
        ctx=dict(BINDING,process=identity,storageBindingSha256="d"*64,
                 inventorySha256="feb6a3517256de479188175d51228710489abbdcd1d7b0de9914a79c6445e383",sealSha256=pin(seal))
        if mode=="leaseLost": current=False
        try:
            parent.dispatch(intent,pin(intent),control(window))
            wait_for(lambda:journal.exists() or None)
            observed=parent.terminal(ctx,lambda:seal+b"\n" if mode=="wrongSeal" else seal)
            assert mode=="positive" and parent.state=="NATIVE_EXITED"
            assert observed["exit"]["sameHandle"] and observed["exit"]["code"]==0
            assert MARK in observed["console"].decode()
            (case/"exit.json").write_bytes(encode(observed["exit"]))
            (case/"console.txt").write_bytes(observed["console"])
            (case/"frame.bmp").write_bytes(observed["frame"])
        except (RuntimeError, ValueError) as error:
            expected={"wrongSeal":"IGAPS_UI_SEAL_PIN","wrongMarker":"IGAPS_CONSOLE_WRONG_OR_DUPLICATE_MARKER","leaseLost":"IGAPS_PARENT_LEASE_SCOPE","closeDenied":"IGAPS_PARENT_CLOSE_DENIED","foreignSubject":"IGAPS_PARENT_DISPATCH_BINDING"}.get(mode)
            assert str(error)==expected,(mode,str(error))
            assert parent.state=="HOLD" and parent.child.observe()["state"]=="RUNNING"
            if mode in ("leaseLost","foreignSubject"): assert not journal.exists()
        result[mode]=dict(events=events,originalExitVerified=parent.state=="NATIVE_EXITED",
                          hold=parent.state=="HOLD")
    finally:
        close_fixture(parent.child)
(out/"riepilogo.json").write_bytes(encode(dict(cases=result,oneRealOriginalGuiProcessPerCase=True,
   sameOriginalHandleAcrossDispatchAndExit=True,registryAndNumericSealSimulated=True,pixInsightStarted=False)))
