"""Post one ordinary close after a durable, signed decision for the original application."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from time import monotonic

from finestra_nativa import user,owned_visible,describe
from fonte_r4 import identity as directory_identity

OPERATION="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
HEX=re.compile(r"[a-f0-9]{64}")
FIELDS={"action","operation","reservation","request","nonce","bindingSha256","descriptorSha256",
        "slot","terminalSha256","frameSha256","pid","hwnd","session","creationFiletime"}
post=user.PostMessageW
post.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
post.restype=w.BOOL


def need(ok,error):
    if not ok:
        raise ValueError(error)


def close_native_once(*, root, request, observe_application, revalidate_window, read_terminal,
                      read_frame, authorize, consume, wait_exit, deadline):
    root=Path(root)
    need(type(request) is dict and set(request)==FIELDS and request["operation"]==OPERATION and
         root.is_absolute() and root.drive=="O:" and root.name==request["reservation"] and
         request["action"]=="CLOSE_NATURAL" and 0<deadline-monotonic()<=10,
         "ZTF_CLOSE_SCOPE")
    need(all(isinstance(request[key],str) and HEX.fullmatch(request[key]) for key in
             ("frameSha256","terminalSha256","descriptorSha256","bindingSha256")),
         "ZTF_CLOSE_PIN")
    request=dict(request)
    identity={key:request[key] for key in ("pid","hwnd","session","creationFiletime")}
    layout={key:request[key] for key in ("operation","reservation","request","nonce","session",
                                      "slot","bindingSha256","descriptorSha256")}
    frame_scope={**identity,"reservation":request["reservation"],"request":request["request"]}
    intent=root/"close-intent.json"
    initial=None
    directory_pins={path:directory_identity(path,directory=True) for path in (root,*root.parents)}

    def guard():
        need(monotonic()<deadline,"ZTF_CLOSE_EXPIRED")
        need(all(directory_identity(path,directory=True)==pin for path,pin in directory_pins.items()),
             "ZTF_CLOSE_DIRECTORY")
        current=observe_application()
        need(all(type(current.get(key)) is type(identity[key]) and current.get(key)==identity[key]
                 for key in ("pid","session","creationFiletime")),"ZTF_CLOSE_ORIGINAL")
        window=revalidate_window()
        need(all(window.get(key)==value for key,value in identity.items()) and
             owned_visible(identity["pid"])==[identity["hwnd"]] and
             all(window.get(key)==value for key,value in describe(identity["hwnd"],identity["pid"]).items()),
             "ZTF_CLOSE_WINDOW")
        terminal=read_terminal()
        need(all(terminal.get(key)==value for key,value in layout.items()) and
             terminal.get("receiptSha256")==request["terminalSha256"] and
             terminal.get("readbackVerified") is True and terminal.get("outcome")=="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW" and
             all(isinstance(terminal.get(key),str) and HEX.fullmatch(terminal[key])
                 for key in ("receiptReadSha256","continuationStartSha256")),"ZTF_CLOSE_TERMINAL")
        frame,metadata=read_frame()
        need(type(frame) is bytes and 0<len(frame)<=16*1024**2 and sha256(frame).hexdigest()==request["frameSha256"] and
             all(metadata.get(key)==value for key,value in frame_scope.items()),"ZTF_CLOSE_FRAME")
        snap=(window,terminal)
        need(initial is None or initial==snap,"ZTF_CLOSE_OBSERVATION_DRIFT")
        return snap

    initial=guard()
    permission=authorize(request.copy())
    need(permission is not None,"ZTF_CLOSE_PERMIT")
    guard()
    evidence=dict(schema="BKL046_ZTF_CLOSE_INTENT_V1",request=request,window=initial[0],
                  terminalReadSha256=initial[1]["receiptReadSha256"],
                  continuationStartSha256=initial[1]["continuationStartSha256"])
    raw=(json.dumps(evidence,sort_keys=True,ensure_ascii=True,separators=(",",":"))+"\n").encode("ascii")
    try:
        file=intent.open("x+b",buffering=0)
    except FileExistsError as error:
        raise ValueError("ZTF_CLOSE_ALREADY_RECORDED") from error
    with file:
        need(file.write(raw)==len(raw),"ZTF_CLOSE_INTENT_WRITE")
        os.fsync(file.fileno())
        file.seek(0)
        need(file.read(len(raw)+1)==raw,"ZTF_CLOSE_INTENT_READBACK")
        guard()
        need(consume(permission,request.copy()) is True,"ZTF_CLOSE_PERMIT")
        guard()
        if not post(identity["hwnd"],0x0010,0,0):
            raise ct.WinError(ct.get_last_error())

    exited=wait_exit()
    need(all(exited.get(key)==identity[key] for key in ("pid","session","creationFiletime")) and
         type(exited.get("exitCode")) is int and exited["exitCode"]==0 and
         not user.IsWindow(identity["hwnd"]) and not owned_visible(identity["pid"]),
         "ZTF_CLOSE_EXIT_UNVERIFIED")
    return {key:request[key] for key in ("reservation","terminalSha256","frameSha256","pid","creationFiletime")} | {
        "exitCode":0,"windowGone":True,"originalHandleVerified":True}