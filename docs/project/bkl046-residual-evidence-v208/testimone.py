"""Labeled non-activating window for exact pixel verification."""
import ctypes as c
from ctypes import wintypes as w
import json
from pathlib import Path
import sys
import time
import subprocess
from threading import Thread

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from native_identity import self_identity
state=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
if state.parent!=Path("O:/") or not state.name.startswith("BKL046-Drizzle-pipe-smoke-fixture-"):
    raise ValueError("isolated witness directory required")
u=c.WinDLL("user32",use_last_error=True)
u.CreateWindowExW.argtypes=[w.DWORD,w.LPCWSTR,w.LPCWSTR,w.DWORD,
    c.c_int,c.c_int,c.c_int,c.c_int,w.HWND,w.HMENU,w.HINSTANCE,c.c_void_p]
u.CreateWindowExW.restype=w.HWND
u.DestroyWindow.argtypes=[w.HWND]
u.DestroyWindow.restype=w.BOOL
def create():
    hwnd=u.CreateWindowExW(0x08000080,"STATIC","BKL046 witness shared title",0x00CF0000,
                            12,12,160,100,None,None,None,None)
    if not hwnd:
        raise c.WinError(c.get_last_error())
    return int(hwnd)
u.IsWindow.argtypes=[w.HWND]
u.IsWindow.restype=w.BOOL
u.PeekMessageW.argtypes=[c.POINTER(w.MSG),w.HWND,w.UINT,w.UINT,w.UINT]
u.PeekMessageW.restype=w.BOOL
u.TranslateMessage.argtypes=[c.POINTER(w.MSG)]
u.DispatchMessageW.argtypes=[c.POINTER(w.MSG)]
u.DispatchMessageW.restype=c.c_ssize_t
g=c.WinDLL("gdi32",use_last_error=True)
g.CreateSolidBrush.argtypes=[w.DWORD]
g.CreateSolidBrush.restype=w.HBRUSH
g.DeleteObject.argtypes=[w.HANDLE]
g.DeleteObject.restype=w.BOOL
u.FillRect.argtypes=[w.HDC,c.POINTER(w.RECT),w.HBRUSH]
u.FillRect.restype=c.c_int
u.GetWindowRect.argtypes=[w.HWND,c.POINTER(w.RECT)]
u.GetWindowRect.restype=w.BOOL
callback=c.WINFUNCTYPE(c.c_ssize_t,w.HWND,w.UINT,w.WPARAM,w.LPARAM)
u.SetWindowLongPtrW.argtypes=[w.HWND,c.c_int,c.c_ssize_t]
u.SetWindowLongPtrW.restype=c.c_ssize_t
u.CallWindowProcW.argtypes=[c.c_void_p,w.HWND,w.UINT,w.WPARAM,w.LPARAM]
u.CallWindowProcW.restype=c.c_ssize_t
original={}
def fill(dc,bounds,color):
    brush=g.CreateSolidBrush(color)
    if brush:
        try:
            u.FillRect(dc,c.byref(bounds),brush)
        finally:
            g.DeleteObject(brush)
class PaintStruct(c.Structure):
    _fields_=[("dc",w.HDC),("erase",w.BOOL),("paint",w.RECT),("restore",w.BOOL),
              ("update",w.BOOL),("reserved",c.c_byte*32)]
u.BeginPaint.argtypes=[w.HWND,c.POINTER(PaintStruct)]
u.BeginPaint.restype=w.HDC
u.EndPaint.argtypes=[w.HWND,c.POINTER(PaintStruct)]
u.EndPaint.restype=w.BOOL
u.GetClientRect.argtypes=[w.HWND,c.POINTER(w.RECT)]
u.GetClientRect.restype=w.BOOL
def draw(hwnd,dc):
    outer=w.RECT()
    if u.GetClientRect(hwnd,c.byref(outer)):
        fill(dc,outer,0x00eba427 if mode=="visible-foreign" else 0x002853b6)
        fill(dc,w.RECT(4,4,34,24),0x007942fd if mode=="visible-foreign" else 0x0090da33)
@callback
def paint(hwnd,msg,wp,lp):
    if msg==0x10:
        with (state/"wm-close.json").open("x",encoding="utf-8") as evidence:
            json.dump({"hwnd":int(hwnd)},evidence)
    if msg==0x318:
        draw(hwnd,wp)
        return 0
    if msg==0x0F:
        ps=PaintStruct()
        dc=u.BeginPaint(hwnd,c.byref(ps))
        if dc:
            try:
                draw(hwnd,dc)
            finally:
                u.EndPaint(hwnd,c.byref(ps))
        return 0
    return u.CallWindowProcW(original[hwnd],hwnd,msg,wp,lp)
def attach(hwnd):
    old=u.SetWindowLongPtrW(hwnd,-4,c.cast(paint,c.c_void_p).value)
    if not old:
        raise c.WinError(c.get_last_error())
    original[hwnd]=old
    return hwnd
windows=[attach(create())]
if mode=="ambiguous":
    windows.append(attach(create()))
u.ShowWindow.argtypes=[w.HWND,c.c_int]
u.ShowWindow.restype=w.BOOL
u.ShowWindow(windows[0],4) # SW_SHOWNOACTIVATE
def relay(process):
    deadline=time.monotonic()+16
    index=0
    while not (state/"close").exists() and time.monotonic()<deadline:
        if (state/"pipe-eof").exists():
            break
        leaf=state/f"pipe-{index}-tx.json"
        if not leaf.exists():
            time.sleep(.01)
            continue
        try:
            frame=leaf.read_bytes()
        except PermissionError:
            time.sleep(.01)
            continue
        process.stdin.write(frame.rstrip(b"\n")+b"\n")
        process.stdin.flush()
        raw=process.stdout.readline()
        if not raw:
            break
        (state/f"pipe-{index}-rx.json").write_bytes(raw)
        index+=1
    process.stdin.close()
    result=process.wait(timeout=7)
    (state/"helper-exit.json").write_text(json.dumps(dict(code=result,
        error=process.stderr.read().decode("utf-8").strip())),encoding="utf-8")

helper=None
path=state/"ready.json"
with path.open("x",encoding="utf-8",newline="\n") as stream:
    stream.write(json.dumps(dict(self_identity(),windows=windows))+"\n")
end=time.monotonic()+20.
if mode=="visible-unresponsive":
    (state/"paused-pump.json").write_text("{}",encoding="utf-8")
    limit=time.monotonic()+12
    while not (state/"close").exists() and time.monotonic()<limit:
        time.sleep(.020)
msg=w.MSG()
while time.monotonic()<end and not (state/"close").exists() and any(u.IsWindow(x) for x in windows):
    if helper is None and (state/"start-helper").exists():
        helper=subprocess.Popen([sys.argv[3],str(state/"endpoint.cjs"),str(state/"handoff.json"),sys.argv[4]],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        Thread(target=relay, args=(helper,), daemon=True).start()
    while u.PeekMessageW(c.byref(msg),None,0,0,1):
        u.TranslateMessage(c.byref(msg))
        u.DispatchMessageW(c.byref(msg))
    time.sleep(.010)
for hwnd in windows:
    if u.IsWindow(hwnd) and not u.DestroyWindow(hwnd):
        raise c.WinError(c.get_last_error())

if helper is not None:
    if not helper.stdin.closed: helper.stdin.close()
    helper.wait(timeout=5)
