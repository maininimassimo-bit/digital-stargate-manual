"""Read the terminal from the same owned window used for capture/close."""
from hashlib import sha256
import ctypes as ct

from owned_console import read_owned_text
from owned_window import get_title
from window_identity import require

from terminal_contract import transcript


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
        return transcript(candidates,self.context)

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
