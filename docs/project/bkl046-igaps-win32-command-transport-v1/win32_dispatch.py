"""Targeted IGAPS command delivery on the already owned Windows process."""
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat

from owned_window import check,require
from win32_command_primitives import checked_message,edit_contents,locate_reviewed_edit,post

HEX=re.compile("[a-f0-9]{64}")
UUID4=re.compile("[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")


def digest(raw):
    return sha256(raw).hexdigest()


def read_exact(file,maximum):
    for component in (*reversed(file.parents),file):
        require(not component.lstat().st_file_attributes&0x400,"IGAPS_WIN32_REPARSE_PATH")
    first=file.lstat()
    require(stat.S_ISREG(first.st_mode) and first.st_nlink==1 and 0<first.st_size<=maximum,
            "IGAPS_WIN32_FILE_TYPE_OR_SIZE")
    fields=("st_dev","st_ino","st_size","st_mtime_ns","st_birthtime_ns","st_nlink")
    def same(info):
        return all(getattr(first,k)==getattr(info,k) for k in fields)
    with file.open("rb") as stream:
        require(same(os.fstat(stream.fileno())),"IGAPS_WIN32_FILE_MOVED")
        raw=stream.read(maximum+1)
        require(len(raw)==first.st_size and same(os.fstat(stream.fileno())),"IGAPS_WIN32_FILE_CHANGED")
    require(same(file.lstat()),"IGAPS_WIN32_FILE_CHANGED")
    return raw


class Win32IgapsDispatch:
    def __init__(self,root,child,revalidate,observe,authorize):
        self.root=Path(root)
        self.child=child
        self.revalidate=revalidate
        self.observe=observe
        self.authorize=authorize
        self.used=False

    def deliver(self,intent_raw,intent_pin,selector):
        require(not self.used,"IGAPS_WIN32_ALREADY_ATTEMPTED")
        self.used=True
        require(type(intent_raw) is bytes and 0<len(intent_raw)<=4096 and digest(intent_raw)==intent_pin,
                "IGAPS_WIN32_INTENT_PIN")
        intent=json.loads(intent_raw)
        require(intent["schema"]=="BKL046_IGAPS_ONE_DISPATCH_V1" and
                all(type(intent[k]) is str and UUID4.fullmatch(intent[k]) for k in ("requestId","reservation")) and
                all(type(intent[k]) is str and HEX.fullmatch(intent[k]) for k in
                    ("subjectSha256","admissionBindingSha256","ticketSha256","scriptSha256")),
                "IGAPS_WIN32_INTENT_SCOPE")
        require(self.root.is_absolute() and self.root.name==intent["requestId"] and
                read_exact(self.root/"dispatch-claim.json",4096)==intent_raw,"IGAPS_WIN32_CLAIM")
        script=self.root/"native.js"
        require(Path(intent["scriptPath"])==script and
                re.fullmatch(r"[A-Za-z]:/[A-Za-z0-9_. /-]+",script.as_posix()),"IGAPS_WIN32_SCRIPT_PATH")
        expected=intent["original"]
        command=f'run -x=auto "{script.as_posix()}"'
        approval=dict(requestId=intent["requestId"],reservation=intent["reservation"],
            intentSha256=intent_pin,control=dict(selector),native=expected,command=command)
        require(self.authorize(approval) is True,"IGAPS_WIN32_AUTHORITY")

        def target():
            require(self.revalidate(intent) is True,"IGAPS_WIN32_LEASE")
            require(read_exact(self.root/"dispatch-claim.json",4096)==intent_raw and
                    digest(read_exact(self.root/"ticket.json",32768))==intent["ticketSha256"] and
                    digest(read_exact(script,131072))==intent["scriptSha256"],
                    "IGAPS_WIN32_DEPLOYED_BYTES")
            native=self.child.observe()
            window=self.observe()
            require(native["state"]=="RUNNING" and native["pid"]==window["pid"]==expected["pid"] and
                    native["creationFiletime"]==window["creationFiletime"]==expected["creationFiletime"] and
                    self.child.session_id==window["sessionId"]==expected["sessionId"] and
                    hex(int(window["hwnd"]))==expected["windowId"],"IGAPS_WIN32_ORIGINAL_CHANGED")
            return locate_reviewed_edit(window,selector)

        hwnd=target()
        require(edit_contents(hwnd)=="","IGAPS_WIN32_FIELD_NOT_EMPTY")
        receipt=self.root/"win32-submit-claim.json"
        raw=json.dumps(approval,sort_keys=True,separators=(",",":")).encode()
        with receipt.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        require(read_exact(receipt,8192)==raw,"IGAPS_WIN32_SUBMIT_CLAIM")
        require(target()==hwnd and edit_contents(hwnd)=="","IGAPS_WIN32_FIELD_CHANGED")
        text=ct.create_unicode_buffer(command)
        require(checked_message(hwnd,0x000C,0,ct.addressof(text))!=0,"IGAPS_WIN32_STAGE_UNCERTAIN")
        require(target()==hwnd and edit_contents(hwnd)==command,"IGAPS_WIN32_STAGED_COMMAND_CHANGED")
        check(post(hwnd,0x0100,13,1))
        return dict(status="DISPATCH_QUEUED_AWAIT_NATIVE_TERMINAL",intentSha256=intent_pin)
