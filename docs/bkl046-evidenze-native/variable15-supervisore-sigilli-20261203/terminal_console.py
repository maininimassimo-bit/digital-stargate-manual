"""Read the terminal from the same owned window used for capture/close."""
from hashlib import sha256
import ctypes as ct

from owned_console import read_owned_text
from owned_window import get_title
from window_identity import require

PREFIX="DSG_BKL046_VARIABLE15_TERMINAL_V1 "


class BoundConsole:
    def __init__(self,ui,context):
        self.ui=ui
        self.context=dict(context)
        self.expected_window=dict(ui.identity)
        self.accepted=None
        self.attempted=False

    def window_snapshot(self,predicate):
        self.ui.scope(self.context,self.expected_window)
        hwnd=int(self.expected_window["windowId"],16)
        title=ct.create_unicode_buffer(1024)
        size=get_title(hwnd,title,len(title))
        require(0<size<len(title)-1 and predicate(title.value),"IGAPS_CONSOLE_WINDOW_TITLE")
        self.ui.scope(self.context,self.expected_window)
        return dict(hwnd=str(hwnd),pid=self.expected_window["pid"],
                    creationFiletime=self.expected_window["creationFiletime"],
                    sessionId=self.expected_window["sessionId"],title=title.value)

    def window(self,predicate):
        return self.window_snapshot(predicate)

    def transcript(self):
        before=self.window_snapshot(lambda title:True)
        current, candidates=read_owned_text(self,before["title"])
        require(current==before and self.window_snapshot(lambda title:True)==before,
                "IGAPS_CONSOLE_WINDOW_CHANGED")
        wanted=PREFIX+" ".join(self.context[k] for k in ("requestId","reservation",
                              "subjectSha256","admissionBindingSha256","inventorySha256"))
        exact=[]
        for item in candidates:
            if not isinstance(item,str):
                continue
            lines=item.splitlines()
            marks=[line.strip() for line in lines if line.strip().startswith(PREFIX)]
            if marks:
                require(marks==[wanted],"IGAPS_CONSOLE_WRONG_OR_DUPLICATE_MARKER")
                require(not any(token in item.casefold() for token in
                     ("access violation","c0000005","pcl win32 system exception")),"IGAPS_CONSOLE_FAULT")
                exact.append(item)
        require(len(exact)==1,"IGAPS_CONSOLE_TERMINAL_MISSING_OR_AMBIGUOUS")
        value=exact[0].encode()
        require(0<len(value)<=65536,"IGAPS_CONSOLE_TEXT_BUDGET")
        return value

    def capture(self):
        require(self.accepted is None and not self.attempted,"IGAPS_CONSOLE_ALREADY_CAPTURED")
        self.attempted=True
        first=self.transcript()
        frame=self.ui.capture(self.context,self.expected_window)
        require(first==self.transcript(),"IGAPS_CONSOLE_CHANGED_DURING_CAPTURE")
        capture=sha256(frame).hexdigest()
        self.accepted=(first,capture)
        return dict(frame=frame,console=first,observation=dict(self.expected_window,
            requestId=self.context["requestId"],reservation=self.context["reservation"],
            captureSha256=capture,consoleSha256=sha256(first).hexdigest()))

    def close(self):
        require(self.accepted is not None,"IGAPS_CONSOLE_CLOSE_NOT_ARMED")
        console,pin=self.accepted
        self.accepted=None
        require(console==self.transcript(),"IGAPS_CONSOLE_CHANGED_BEFORE_CLOSE")
        return self.ui.close(self.context,self.expected_window,pin)
