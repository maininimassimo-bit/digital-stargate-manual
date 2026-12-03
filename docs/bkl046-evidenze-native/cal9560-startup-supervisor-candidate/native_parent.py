"""Own the original GUI child throughout native dispatch and terminal close."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from time import monotonic,sleep

from native_identity import _api,handle_facts
from owned_window import OriginalChild,PIXINSIGHT_IMAGE,PIXINSIGHT_SHA256,require
from supervisor_ui import IgapsWindow
from terminal_console import BoundConsole
from win32_dispatch import HEX, UUID4, Win32IgapsDispatch, read_exact

FLAGS=("-n","--automation-mode","--no-startup-scripts","--no-startup-check-updates")
SCOPE=("requestId","reservation","subjectSha256","admissionBindingSha256")


class ExactChild:
    def __init__(self,child):
        self.child=child
        self.handle=int(child._child._handle)
        self.object=child._child
        self.handle_object=child._child._handle
        self.k=_api()
        self.identity=child.observe()
        require(self.identity["state"]=="RUNNING","IGAPS_PARENT_CHILD_NOT_LIVE")

    def _facts(self):
        require(self.child._child is self.object and self.object._handle is self.handle_object and
                int(self.object._handle)==self.handle,"IGAPS_PARENT_ORIGINAL_HANDLE_CHANGED")
        facts=handle_facts(self.k,self.handle)
        require(all(facts[k]==self.identity[k] for k in ("pid","creationFiletime")),
                "IGAPS_PARENT_ORIGINAL_IDENTITY_CHANGED")
        return facts

    def wait(self,timeout):
        require(type(timeout) in (int,float) and 0<timeout<=30,"IGAPS_PARENT_WAIT_DEADLINE")
        end=monotonic()+timeout
        while (facts:=self._facts())["exited"] is False and monotonic()<end:
            sleep(.02)
        state=self.child.observe()
        require(state["pid"]==facts["pid"] and state["exitCode"]==facts["exitCode"],
                "IGAPS_PARENT_EXIT_READBACK")
        return dict(facts,observationExpired=not facts["exited"])


class NativeParent:
    def __init__(self,directory,binding,readLease,allow,spawn):
        self.directory=Path(directory)
        self.binding=deepcopy(binding)
        self.readLease=readLease
        self.allow=allow
        self.spawn=spawn
        self.state="NEW"
        self.child=None
        self.title=None

    def lease(self):
        shown=self.readLease()
        require(shown and all(shown.get(k)==self.binding[k] for k in SCOPE) and
                shown.get("originalParent")==self.binding["originalParent"],"IGAPS_PARENT_LEASE_SCOPE")
        return True

    def start(self):
        require(self.state=="NEW","IGAPS_PARENT_START_USED")
        self.state="HOLD"
        self.lease()
        require(self.allow("START",dict(self.binding)) is True,"IGAPS_PARENT_START_DENIED")
        self.lease()
        self.child=self.spawn()
        self.original=ExactChild(self.child)
        self.lease()
        self.state="STARTED"
        return dict(self.original.identity)

    def select(self,title):
        require(self.state=="STARTED" and type(title) is str and 0<len(title)<=200,"IGAPS_PARENT_SELECT")
        self.lease()
        self.title=title
        window=self.window()
        self.identity=dict(pid=window["pid"],creationFiletime=window["creationFiletime"],
            sessionId=window["sessionId"],windowId=hex(int(window["hwnd"])))
        self.state="SELECTED"
        return dict(self.identity)

    def window(self):
        self.original._facts()
        return self.child.window(lambda title:title==self.title)

    def dispatch(self,intent,pin,selector):
        require(self.state=="SELECTED","IGAPS_PARENT_DISPATCH_USED")
        self.state="HOLD"
        value=json.loads(intent)
        require(all(value.get(k)==self.binding[k] for k in SCOPE) and
                value["original"]==self.identity,"IGAPS_PARENT_DISPATCH_BINDING")
        def permit(approved):
            return (all(approved.get(k)==self.binding[k] for k in ("requestId","reservation")) and
                    approved["native"]==self.identity and self.allow("DISPATCH",approved) is True)
        driver=Win32IgapsDispatch(self.directory,self.child,lambda _:self.lease(),self.window,permit)
        result=driver.deliver(intent,pin,selector)
        self.state="DISPATCHED"
        return result


    def accept_startup(self, ticket_pin):
        require(self.state=="SELECTED","CAL9560_STARTUP_ORDER")
        self.state="HOLD"
        self.lease()
        require(type(ticket_pin) is str and HEX.fullmatch(ticket_pin),"CAL9560_STARTUP_TICKET_PIN")
        ticket_path=self.directory/"ticket.json"
        raw=read_exact(ticket_path,32768)
        require(sha256(raw).hexdigest()==ticket_pin,"CAL9560_STARTUP_TICKET_PIN")
        body=json.loads(raw)["body"]
        ticket_id=body["ticketId"]
        require(type(ticket_id) is str and UUID4.fullmatch(ticket_id),"CAL9560_STARTUP_TICKET_ID")
        binding=body["launchContext"]["config"]["binding"]
        require(all(binding.get(key)==self.binding[key] for key in SCOPE) and
                binding.get("operation")=="BKL046_SATURATION_CAL9560_DSG_SHARED_001" and
                binding.get("nativePeer")=={key:self.identity[key] for key in ("pid","creationFiletime")},
                "CAL9560_STARTUP_TICKET_SCOPE")
        claim_path=self.directory/"claims"/(ticket_id+".claim")
        claim=read_exact(claim_path,8192) if claim_path.exists() else None
        expected={"ticketSha256":ticket_pin,"requestId":self.binding["requestId"],"processId":self.identity["pid"]}
        require(claim is not None and json.loads(claim)==expected,"CAL9560_STARTUP_CLAIM")
        approval={**self.binding,"native":dict(self.identity),"ticketSha256":ticket_pin,
                  "claimSha256":sha256(claim).hexdigest()}
        require(self.allow("STARTUP",approval) is True,"CAL9560_STARTUP_AUTHORITY")
        self.lease()
        window=self.window()
        require(window["pid"]==self.identity["pid"] and window["creationFiletime"]==self.identity["creationFiletime"] and
                window["sessionId"]==self.identity["sessionId"] and hex(int(window["hwnd"]))==self.identity["windowId"],
                "CAL9560_STARTUP_WINDOW_CHANGED")
        require(read_exact(ticket_path,32768)==raw and read_exact(claim_path,8192)==claim,
                "CAL9560_STARTUP_CHANGED")
        self.state="STARTUP_ACCEPTED"
        return approval


    def terminal(self,context,readSeal):
        require(self.state in ("DISPATCHED","STARTUP_ACCEPTED"),"IGAPS_PARENT_TERMINAL_ORDER")
        self.state="HOLD"
        self.lease()
        require(all(context.get(k)==self.binding[k] for k in SCOPE) and
                context["process"]==self.identity,"IGAPS_PARENT_TERMINAL_BINDING")
        console=BoundConsole(IgapsWindow(self.original,context,readSeal),context)
        captured=console.capture()
        self.lease()
        require(self.allow("CLOSE",dict(captured["observation"],sealSha256=context["sealSha256"])) is True,
                "IGAPS_PARENT_CLOSE_DENIED")
        self.lease()
        exit=console.close()
        self.lease()
        self.state="NATIVE_EXITED"
        return dict(captured,exit=exit,consoleSha256=sha256(captured["console"]).hexdigest())


def pixinsight_child():
    """Called by NativeParent after live admission and one-shot authorization."""
    child=OriginalChild()
    child.launch(PIXINSIGHT_IMAGE,PIXINSIGHT_SHA256,FLAGS)
    return child

