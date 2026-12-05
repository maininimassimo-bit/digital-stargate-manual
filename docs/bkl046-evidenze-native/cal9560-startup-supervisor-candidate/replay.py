import base64
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic,sleep

base,out,archive=map(Path,sys.argv[1:])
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


from zipfile import ZipFile
from uuid import uuid4
import runpy

freeze=runpy.run_path(str(base/"freeze_outputs.py"))["freeze"]
with ZipFile(archive) as z:
    metrics=z.read("numerical/uscite.json")
fixture=str(json.loads(metrics)["fixtureSha256"])
results={}
for mode in ("bound","foreignClaim"):
    case=out/mode
    case.mkdir()
    BINDING.update(requestId=str(uuid4()),reservation=str(uuid4()))
    scope={k:v for k,v in BINDING.items() if k!="originalParent"}
    dispatch=case/BINDING["requestId"]
    dispatch.mkdir()
    products=case/"outputs"
    products.mkdir()
    (products/"numerical").mkdir()
    journal=case/"command.txt"
    (case/"metrics.input").write_bytes(metrics)
    marker_prefix=PREFIX+" ".join(scope[k] for k in ("requestId","reservation","subjectSha256","admissionBindingSha256"))
    events=[]
    def allow(action,payload):
        events.append(action)
        return payload["requestId"]==scope["requestId"] and payload["reservation"]==scope["reservation"]
    parent=NativeParent(dispatch,BINDING,lambda:BINDING,allow,lambda:launch(journal,marker_prefix))
    try:
        parent.start()
        identity=wait_for(lambda:parent.select(TITLE))
        window=parent.window()
        expected=dict(scope,inputManifestSha256=fixture,pid=identity["pid"],creationFiletime=identity["creationFiletime"])
        (case/"binding.input").write_bytes(encode(expected))

        claims=dispatch/"claims"
        claims.mkdir()
        ticket_id=str(uuid4())
        body=dict(ticketId=ticket_id,launchContext=dict(config=dict(binding=dict(
            scope,operation="BKL046_SATURATION_CAL9560_DSG_SHARED_001",
            nativePeer={key:identity[key] for key in ("pid","creationFiletime")}))))
        ticket_raw=encode(dict(body=body,signature="fixture"))
        ticket=(dispatch/"ticket.json")
        ticket.write_bytes(ticket_raw)
        claim=dict(ticketSha256=pin(ticket_raw),requestId=scope["requestId"],processId=identity["pid"])
        if mode=="foreignClaim":
            claim["processId"]+=1
        (claims/(ticket_id+".claim")).write_bytes(encode(claim))
        if mode=="foreignClaim":
            try:
                parent.accept_startup(pin(ticket_raw))
            except (RuntimeError, ValueError) as error:
                assert str(error)=="CAL9560_STARTUP_CLAIM" and parent.state=="HOLD"
                assert events==["START"] and not (products/"numerical-seal.json").exists()
                results[mode]=dict(held=True,captureOrCloseSent=False)
                continue
            raise AssertionError("foreign claim accepted")
        proof=parent.accept_startup(pin(ticket_raw))
        assert parent.state=="STARTUP_ACCEPTED" and proof["native"]==identity
        (case/"start-fixture").write_bytes(b"")
        seal_file=products/"numerical-seal.json"
        wait_for(lambda:seal_file.exists() and seal_file.stat().st_size>0 or None)
        wait_for(lambda:(case/"started-fixture").exists() or None)
        seal=seal_file.read_bytes()
        assert json.loads((products/"binding.json").read_bytes())==expected
        seal_row=json.loads(seal)
        assert seal_row["bindingSha256"]==pin((products/"binding.json").read_bytes())
        assert seal_row["manifestSha256"]==pin(metrics)
        context=dict(scope,process=identity,storageBindingSha256=seal_row["bindingSha256"],
                     inventorySha256=seal_row["manifestSha256"],sealSha256=pin(seal))
        observed=parent.terminal(context,seal_file.read_bytes)
        assert observed["exit"]["code"]==0 and observed["exit"]["sameHandle"] and parent.state=="NATIVE_EXITED"
        assert (marker_prefix+" "+pin(metrics)).encode() in observed["console"]
        assert observed["observation"]["pid"]==expected["pid"]
        frozen=freeze(products,case/"numerical.zip",expected)
        assert frozen["sealSha256"]==pin(seal)
        assert frozen["inventorySha256"]==pin(metrics)
        (case/"exit.json").write_bytes(encode(observed["exit"]))
        (case/"console.txt").write_bytes(observed["console"])
        (case/"frame.bmp").write_bytes(observed["frame"])
        results[mode]=dict(events=events,archiveAndConsoleShareInventory=True,sameWitnessHandle=True,
                           originalExit=0,cases=frozen["cases"],checks=frozen["checks"])
    finally:
        close_fixture(parent.child)
print(json.dumps(dict(cases=results,realWitnessWindow=True,startedViaFixtureTimer=True,syntheticTicketAndClaim=True,
    archivedMetricsReused=True,registryAndAdmissionSimulated=True,pixInsightStarted=False),sort_keys=True))


