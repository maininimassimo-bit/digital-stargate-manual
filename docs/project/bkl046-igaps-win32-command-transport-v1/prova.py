import base64
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic,sleep

base,out=map(Path,sys.argv[1:])
sys.path.insert(0,str(base))
from owned_window import OriginalChild, WindowCallback, bind, check, ui, wt
from win32_dispatch import Win32IgapsDispatch, digest
from win32_command_primitives import checked_message

title="BKL-046 IGAPS identical witness title"
powershell=Path(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
source=(base/"witness-edit.ps1").read_text()
assert sha256((base/"witness-edit.ps1").read_bytes()).hexdigest()=="a12b953a4dfb6aa3155f75889dacfadd7ca7a48dbbd992007b7d806deec62e61"

def wait_for(fn,limit=8):
    end=monotonic()+limit
    while monotonic()<end:
        found=fn()
        if found is not None:
            return found
        sleep(.04)
    raise RuntimeError("IGAPS_WITNESS_TIMEOUT")


def launch(journal):
    child=OriginalChild()
    code="& {\n"+source+"\n} -Title '"+title+"' -Result '"+str(journal)+"'"
    payload=base64.b64encode(code.encode("utf-16-le")).decode()
    child.launch(powershell,digest(powershell.read_bytes()),
                 ["-NoProfile","-NonInteractive","-EncodedCommand",payload],no_console=True)
    return child


def window(child):
    try:
        return child.window(lambda value:value==title)
    except RuntimeError as error:
        if str(error)!="ORIGINAL_WINDOW_NOT_UNIQUE":
            raise
        return None


def selector(original):
    children=bind(ui,"EnumChildWindows",[wt.HWND,WindowCallback,wt.LPARAM],wt.BOOL)
    classname=bind(ui,"GetClassNameW",[wt.HWND,wt.LPWSTR,ct.c_int],ct.c_int)
    control_id=bind(ui,"GetDlgCtrlID",[wt.HWND],ct.c_int)
    found=[]
    @WindowCallback
    def inspect(hwnd,_):
        name=ct.create_unicode_buffer(256)
        if classname(hwnd,name,len(name)) and name.value.startswith("WindowsForms10.EDIT."):
            found.append(dict(hwnd=str(hwnd),className=name.value,controlId=control_id(hwnd)))
        return True
    children(int(original["hwnd"]),inspect,0)
    assert len(found)==1
    return found[0]


def reject(fn,reason):
    try:
        fn()
    except RuntimeError as error:
        assert str(error)==reason,str(error)
    else:
        raise AssertionError(reason)


request="10000000-1000-4000-9000-000000000001"
reservation="20000000-2000-4000-9000-000000000001"
root=out/request
root.mkdir()
original_journal=out/"original-received.txt"
foreign_journal=out/"foreign-received.txt"
script=root/"native.js"
script.write_bytes(b"// inert WinForms fixture, no script is executed\n")
ticket=root/"ticket.json"
ticket.write_bytes(b"synthetic checked ticket")
original=launch(original_journal)
foreign=None
try:
    original_window=wait_for(lambda:window(original))
    foreign=launch(foreign_journal)
    foreign_window=wait_for(lambda:window(foreign))
    assert original_window["hwnd"]!=foreign_window["hwnd"]
    raw=json.dumps(dict(schema="BKL046_IGAPS_ONE_DISPATCH_V1",requestId=request,reservation=reservation,
        subjectSha256="a"*64,admissionBindingSha256="b"*64,ticketSha256=digest(ticket.read_bytes()),
        scriptPath=str(script),scriptSha256=digest(script.read_bytes()),
        original=dict(pid=original_window["pid"],creationFiletime=original_window["creationFiletime"],
                      sessionId=original_window["sessionId"],windowId=hex(int(original_window["hwnd"]))))).encode()
    pin=digest(raw)
    (root/"dispatch-claim.json").write_bytes(raw)
    control=selector(original_window)
    other=selector(foreign_window)
    def instance(lease=True,authorized=True):
        return Win32IgapsDispatch(root,original,lambda _ :lease,lambda:window(original),
                                  lambda _ :authorized)
    def verify_reject(transport,target,reason):
        reject(lambda:transport.deliver(raw,pin,target),reason)
        assert not original_journal.exists() and not foreign_journal.exists()
    verify_reject(instance(authorized=False),control,"IGAPS_WIN32_AUTHORITY")
    verify_reject(instance(lease=False),control,"IGAPS_WIN32_LEASE")
    verify_reject(instance(),other,"TRANSPORT_COMMAND_CONTROL_MISSING")
    saved=ticket.read_bytes()
    ticket.write_bytes(saved+b"x")
    verify_reject(instance(),control,"IGAPS_WIN32_DEPLOYED_BYTES")
    ticket.write_bytes(saved)
    driver=instance()
    result=driver.deliver(raw,pin,control)
    assert result==dict(status="DISPATCH_QUEUED_AWAIT_NATIVE_TERMINAL",intentSha256=pin)
    reject(lambda:driver.deliver(raw,pin,control),"IGAPS_WIN32_ALREADY_ATTEMPTED")
    text=wait_for(lambda:original_journal.read_text() if original_journal.exists() else None)
    empty=ct.create_unicode_buffer("")
    assert checked_message(int(control["hwnd"]),0x000C,0,ct.addressof(empty))!=0
    repeated=instance()
    try:
        repeated.deliver(raw,pin,control)
    except FileExistsError:
        pass
    else:
        raise AssertionError("Second delivery succeeded")
    assert original_journal.read_text()==text
    assert text.splitlines()==[f'run -x=auto "{script.as_posix()}"']
    assert not foreign_journal.exists()
    assert (root/"win32-submit-claim.json").is_file()
    (out/"reply.json").write_text(json.dumps(result),encoding="utf-8")
finally:
    for child in (foreign,original):
        if child and child.observe()["state"]=="RUNNING":
            bound=window(child)
            assert bound is not None
            post=bind(ui,"PostMessageW",[wt.HWND,wt.UINT,wt.WPARAM,wt.LPARAM],wt.BOOL)
            check(post(int(bound["hwnd"]),0x10,0,0))
        if child:
            done=wait_for(lambda:child.observe() if child.observe()["state"]=="EXITED" else None)
            assert done["exitCode"]==0
summary=dict(realOwnedWin32Delivery=True,oneKeydownObserved=True,persistentClaimBlocksSecondDriver=True,foreignControlUnaffected=True,
    negativeControls=["missingActionAuthority","leaseLost","foreignControl","modifiedTicket","repeat"],
    commandNotExecutedByWitness=True,actualPixInsightControlQualified=False,pixInsightStarted=False)
(out/"riepilogo.json").write_text(json.dumps(summary,sort_keys=True),encoding="utf-8")
