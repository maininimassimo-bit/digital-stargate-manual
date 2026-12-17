"""Capture and close only the bound original window."""
import ctypes as c
from ctypes import wintypes as w
import struct
from window_identity import Windows,_bind,require

class BitmapInfoHeader(c.Structure):
    _fields_=[("size",w.DWORD),("width",w.LONG),("height",w.LONG),
              ("planes",w.WORD),("bit_count",w.WORD),("compression",w.DWORD),
              ("image_size",w.DWORD),("x_density",w.LONG),("y_density",w.LONG),
              ("colors",w.DWORD),("important",w.DWORD)]

def _api():
    u=c.WinDLL("user32",use_last_error=True)
    g=c.WinDLL("gdi32",use_last_error=True)
    for fn,result,types in (
        (u.GetWindowRect,w.BOOL,[w.HWND,c.POINTER(w.RECT)]),
        (u.PrintWindow,w.BOOL,[w.HWND,w.HDC,w.UINT]),
        (u.PostMessageW,w.BOOL,[w.HWND,w.UINT,w.WPARAM,w.LPARAM]),
        (g.CreateCompatibleDC,w.HDC,[w.HDC]),
        (g.CreateDIBSection,w.HBITMAP,[w.HDC,c.POINTER(BitmapInfoHeader),w.UINT,
            c.POINTER(c.c_void_p),w.HANDLE,w.DWORD]),
        (g.SelectObject,w.HANDLE,[w.HDC,w.HANDLE]),
        (g.DeleteObject,w.BOOL,[w.HANDLE]),
        (g.DeleteDC,w.BOOL,[w.HDC]),
    ):
        fn.restype=result
        fn.argtypes=types
    return u,g

class OwnedWindow:
    def __init__(self, process, *, require_visible=True):
        self._api=Windows()
        self._process=process
        self._visible=require_visible
        self.identity=_bind(process,require_visible,self._api)
        self._attempted=False

    def _same(self):
        current=_bind(self._process,self._visible,self._api)
        require(current==self.identity,"original window changed")
        return current["hwnd"]

    def capture_bmp(self):
        hwnd=self._same()
        u,g=_api()
        rectangle=w.RECT()
        require(u.GetWindowRect(hwnd,c.byref(rectangle)),"window dimensions unavailable")
        width,height=rectangle.right-rectangle.left,rectangle.bottom-rectangle.top
        require(0<width<=8192 and 0<height<=8192,"window dimensions outside capture bounds")
        size=width*height*4
        hdr=BitmapInfoHeader(c.sizeof(BitmapInfoHeader),width,-height,1,32,0,size,0,0,0,0)
        dc=g.CreateCompatibleDC(None)
        require(bool(dc),"capture memory DC unavailable")
        bitmap=None
        prior=None
        bad=(None,0,c.c_void_p(-1).value)
        try:
            pixels=c.c_void_p()
            bitmap=g.CreateDIBSection(dc,c.byref(hdr),0,c.byref(pixels),None,0)
            require(bool(bitmap) and bool(pixels.value),"capture DIB allocation unavailable")
            prior=g.SelectObject(dc,bitmap)
            require(prior not in bad,"capture bitmap could not be selected")
            require(self._same()==hwnd,"window changed before capture")
            require(u.PrintWindow(hwnd,dc,0),
                    "owned window capture did not respond")
            raw=c.string_at(pixels,size)
        finally:
            if prior not in bad:
                g.SelectObject(dc,prior)
            if bitmap:
                g.DeleteObject(bitmap)
            g.DeleteDC(dc)
        require(self._same()==hwnd,"window changed during capture")
        require(any(raw),"empty window capture")
        offset=14+c.sizeof(BitmapInfoHeader)
        return struct.pack("<2sIHHI",b"BM",offset+size,0,0,offset)+bytes(hdr)+raw

    def request_close_once(self):
        require(not self._attempted,"original window close already attempted")
        hwnd=self._same()
        self._attempted=True
        u,_=_api()
        require(u.PostMessageW(hwnd,0x10,0,0),"normal close request failed")
