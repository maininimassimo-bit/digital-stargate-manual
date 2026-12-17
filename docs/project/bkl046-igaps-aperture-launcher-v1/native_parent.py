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
from terminal_contract import SCOPE as TERMINAL_SCOPE, verify_seal
from startup_intent import validate_startup
from window_identity import bind_visible_window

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

    def lease(self):
        shown=self.readLease()
        require(shown and all(shown.get(k)==self.binding[k] for k in SCOPE) and
                shown.get("originalParent")==self.binding["originalParent"],"IGAPS_PARENT_LEASE_SCOPE")
        return True

    def start(self,intent_pin):
        require(self.state=="NEW","IGAPS_PARENT_START_USED")
        self.state="HOLD"
        self.lease()
        require(self.allow("START",dict(self.binding)) is True,"IGAPS_PARENT_START_DENIED")
        self.lease()
        path=validate_startup(self.directory,self.binding,intent_pin,claim=True)
        self.lease()
        validate_startup(self.directory,self.binding,intent_pin,claim=False)
        self.child=self.spawn(path)
        self.original=ExactChild(self.child)
        self.lease()
        self.state="STARTED"
        return dict(self.original.identity)

    def select(self):
        require(self.state=="STARTED","IGAPS_PARENT_SELECT")
        deadline=monotonic()+20
        while True:
            self.lease()
            try:
                window=bind_visible_window(self.original)
                break
            except ValueError as error:
                if str(error)!="no unique original top-level window, candidates=0" or monotonic()>=deadline:
                    raise
                sleep(0.15)
        self.identity=dict(pid=window["pid"],creationFiletime=window["creationFiletime"],
            sessionId=window["session"],windowId=hex(window["hwnd"]))
        self.state="SELECTED"
        return dict(self.identity)


    def terminal(self,context,readSeal):
        require(self.state=="SELECTED","IGAPS_PARENT_TERMINAL_ORDER")
        self.state="HOLD"
        self.lease()
        require(all(context.get(k)==self.binding[k] for k in TERMINAL_SCOPE) and
                context.get("originalParent")==self.binding["originalParent"] and
                context["process"]==self.identity,"IGAPS_PARENT_TERMINAL_BINDING")
        verify_seal(readSeal(),context)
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


def pixinsight_child(path):
    """Called by NativeParent after live admission and one-shot authorization."""
    child=OriginalChild()
    child.launch(PIXINSIGHT_IMAGE,PIXINSIGHT_SHA256,(*FLAGS,"-r="+str(path)))
    return child
