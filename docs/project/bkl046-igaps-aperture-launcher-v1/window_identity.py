"""Bind a unique top-level window to a retained original process handle."""
import ctypes as c
from ctypes import wintypes as w
import os

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

class Windows:
    def __init__(self):
        u=c.WinDLL("user32",use_last_error=True)
        k=c.WinDLL("kernel32",use_last_error=True)
        callback=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
        u.EnumWindows.argtypes=[callback,w.LPARAM]
        u.EnumWindows.restype=w.BOOL
        u.IsWindow.argtypes=[w.HWND]
        u.IsWindow.restype=w.BOOL
        u.IsWindowVisible.argtypes=[w.HWND]
        u.IsWindowVisible.restype=w.BOOL
        u.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)]
        u.GetWindowThreadProcessId.restype=w.DWORD
        k.ProcessIdToSessionId.argtypes=[w.DWORD,c.POINTER(w.DWORD)]
        k.ProcessIdToSessionId.restype=w.BOOL
        u.GetWindowLongPtrW.argtypes=[w.HWND,c.c_int]
        u.GetWindowLongPtrW.restype=c.c_ssize_t
        u.GetWindow.argtypes=[w.HWND,w.UINT]
        u.GetWindow.restype=w.HWND
        self.u,self.k,self.callback=u,k,callback

    def session(self,pid):
        value=w.DWORD()
        if not self.k.ProcessIdToSessionId(pid,c.byref(value)):
            raise c.WinError(c.get_last_error())
        return int(value.value)

    def owner(self,hwnd):
        require(self.u.IsWindow(hwnd),"original HWND no longer exists")
        pid=w.DWORD()
        thread=self.u.GetWindowThreadProcessId(hwnd,c.byref(pid))
        require(thread and pid.value,"window ownership is unavailable")
        return int(pid.value),int(thread)

    def windows(self,pid,*,visible):
        found=[]
        @self.callback
        def inspect(hwnd, unused):
            owner=w.DWORD()
            thread=self.u.GetWindowThreadProcessId(hwnd,c.byref(owner))
            style=self.u.GetWindowLongPtrW(hwnd,-16)
            captioned=(style&0x00C00000)==0x00C00000
            unowned=not self.u.GetWindow(hwnd,4)
            if thread and owner.value==pid and captioned and unowned and (not visible or self.u.IsWindowVisible(hwnd)):
                found.append((int(hwnd),int(thread)))
            return True
        if not self.u.EnumWindows(inspect,0):
            raise c.WinError(c.get_last_error())
        return found

def _bind(observer,visible,api):
    before=observer._facts()
    require(before["exited"] is False,"original process exited")
    pid=before["pid"]
    session=api.session(pid)
    require(session>0 and session==api.session(os.getpid()),"window outside the current interactive session")
    choices=api.windows(pid,visible=visible)
    require(len(choices)==1,f"no unique original top-level window, candidates={len(choices)}")
    hwnd,thread=choices[0]
    require(api.owner(hwnd)==(pid,thread),"window owner changed")
    after=observer._facts()
    require(before==after and after["exited"] is False,"original child changed during window binding")
    return {"pid":pid,"creationFiletime":before["creationFiletime"],
            "session":session,"thread":thread,"hwnd":hwnd}

def bind_visible_window(observer):
    return _bind(observer,True,Windows())

def revalidate_visible_window(observer,expected):
    observed=bind_visible_window(observer)
    require(observed==expected,"original window no longer matches the capture target")
    return observed
