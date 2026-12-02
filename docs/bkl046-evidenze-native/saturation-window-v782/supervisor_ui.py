"""IGAPS window custody from one retained Windows child handle."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from hashlib import sha256
import json
import re

from capture_worker import BoundedOwnedWindow
from window_identity import Windows,require

HEX=re.compile("[a-f0-9]{64}")
EPOCH=datetime(1601,1,1,tzinfo=timezone.utc)


def pin(raw):
    return sha256(raw).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


class IgapsWindow:
    def __init__(self, original, context, readSeal):
        self.original=original
        self.context=deepcopy(context)
        self.window=BoundedOwnedWindow(original)
        raw=self.window.identity
        self.identity=dict(pid=raw["pid"], creationFiletime=raw["creationFiletime"],
                           sessionId=raw["session"],windowId=hex(raw["hwnd"]))
        require(self.identity==context["process"],"IGAPS_UI_PROCESS_BINDING")
        require(all(type(context.get(k)) is str and HEX.fullmatch(context[k]) for k in
                    ("subjectSha256","admissionBindingSha256","sealSha256","storageBindingSha256",
                     "inventorySha256")),"IGAPS_UI_PINS")
        self.readSeal=readSeal
        self.captureSha256=None
        self.closeAttempted=False

    def scope(self, context, video):
        require(context==self.context and video==self.identity,"IGAPS_UI_WINDOW_SCOPE")
        self.window.verify_live()

    def seal(self):
        raw=self.readSeal()
        require(type(raw) is bytes and 0<len(raw)<=4096 and pin(raw)==self.context["sealSha256"],
                "IGAPS_UI_SEAL_PIN")
        expected=dict(schema="BKL046_SATURATION_NUMERICAL_SEAL_V1",
             bindingSha256=self.context["storageBindingSha256"],
             manifestSha256=self.context["inventorySha256"],cases=32,checks=160,apertureRefusals=2)
        require(json.loads(raw)==expected,"IGAPS_UI_SEAL_BINDING")

    def capture(self, context, window, timeout=10):
        self.scope(context,window)
        self.seal()
        image=self.window.capture_bmp(timeout=timeout)
        self.scope(context,window)
        self.seal()
        self.captureSha256=pin(image)
        return image

    def close(self, context, window, capture_sha, timeout=15):
        require(not self.closeAttempted,"IGAPS_UI_CLOSE_ALREADY_ATTEMPTED")
        self.scope(context,window)
        require(self.captureSha256 is not None and self.captureSha256==capture_sha,
                "IGAPS_UI_CAPTURE_PIN")
        self.seal()
        self.closeAttempted=True
        sent=utc()
        self.window.request_close_once()
        end=self.original.wait(timeout)
        require(end["pid"]==self.identity["pid"] and
                end["creationFiletime"]==self.identity["creationFiletime"] and
                end["exited"] is True and end["exitCode"]==0 and not end["observationExpired"],
                "IGAPS_UI_EXIT_UNCONFIRMED")
        require(not Windows().u.IsWindow(int(self.identity["windowId"],16)),"IGAPS_UI_WINDOW_STILL_EXISTS")
        exited=(EPOCH+timedelta(microseconds=int(end["exitFiletime"])//10)).isoformat()
        require(datetime.fromisoformat(sent)<=datetime.fromisoformat(exited),"IGAPS_UI_EXIT_ORDER")
        return dict(self.identity,code=0,normalClose=True,sameHandle=True,closedUtc=sent,exitedUtc=exited,
                    captureSha256=capture_sha,sealSha256=self.context["sealSha256"],
                    requestId=context["requestId"],reservation=context["reservation"])
