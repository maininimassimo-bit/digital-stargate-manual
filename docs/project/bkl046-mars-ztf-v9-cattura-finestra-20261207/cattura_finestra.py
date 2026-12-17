"""Capture only a verified native window using a time-bounded worker."""
import ctypes as ct
from ctypes import wintypes as w
import json
from pathlib import Path
import struct
import subprocess
import sys
import zlib

sys.path.insert(0,str(Path(__file__).parent))

from conferma import wire
from finestra_nativa import describe, owned_visible, require, user
from fonte_r4 import ProcessWitness

PNG = b"\x89PNG\r\n\x1a\n"
CAP = 16*1024**2
gdi = ct.WinDLL("gdi32", use_last_error=True)


class BitmapHeader(ct.Structure):
    _fields_ = [
        ("size",w.DWORD),("width",w.LONG),("height",w.LONG),("planes",w.WORD),
        ("bits",w.WORD),("compression",w.DWORD),("sizeImage",w.DWORD),
        ("xPels",w.LONG),("yPels",w.LONG),("colors",w.DWORD),("important",w.DWORD),
    ]


def api(library,name,ret,*args):
    method=getattr(library,name)
    method.argtypes=args
    method.restype=ret
    return method


rect_for=api(user,"GetWindowRect",w.BOOL,w.HWND,ct.POINTER(w.RECT))
minimized=api(user,"IsIconic",w.BOOL,w.HWND)
hung=api(user,"IsHungAppWindow",w.BOOL,w.HWND)
render=api(user,"PrintWindow",w.BOOL,w.HWND,w.HDC,w.UINT)
create_dc=api(gdi,"CreateCompatibleDC",w.HDC,w.HDC)
delete_dc=api(gdi,"DeleteDC",w.BOOL,w.HDC)
bitmap=api(gdi,"CreateDIBSection",w.HBITMAP,w.HDC,ct.POINTER(BitmapHeader),w.UINT,
           ct.POINTER(ct.c_void_p),w.HANDLE,w.DWORD)
select=api(gdi,"SelectObject",w.HANDLE,w.HDC,w.HANDLE)
delete=api(gdi,"DeleteObject",w.BOOL,w.HANDLE)


def geometry(hwnd):
    rect=w.RECT()
    require(rect_for(hwnd,ct.byref(rect)) and not minimized(hwnd) and not hung(hwnd),
            "ZTF_CAPTURE_WINDOW_GEOMETRY")
    return rect.left,rect.top,rect.right-rect.left,rect.bottom-rect.top


def chunk(name,data):
    return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))


def encode_frame(pixels,width,height):
    rgb=bytearray(width*height*3)
    rgb[0::3]=pixels[2::4]
    rgb[1::3]=pixels[1::4]
    rgb[2::3]=pixels[0::4]
    require(any(rgb[offset::3] != rgb[offset:offset+1]*(width*height) for offset in range(3)),
            "ZTF_CAPTURE_UNIFORM_FRAME")
    stride=3*width
    scanlines=b"".join(b"\0"+rgb[i:i+stride] for i in range(0,len(rgb),stride))
    header=struct.pack(">IIBBBBB",width,height,8,2,0,0,0)
    result=PNG+chunk(b"IHDR",header)+chunk(b"IDAT",zlib.compress(scanlines,3))+chunk(b"IEND",b"")
    require(len(result)<=CAP,"ZTF_CAPTURE_FRAME_CAP")
    return result


def acquire(window):
    identity={key:window[key] for key in ("pid","session","creationFiletime")}
    pid,hwnd=identity["pid"],window["hwnd"]
    witness=ProcessWitness(pid,int(identity["creationFiletime"]),identity["session"])

    def check():
        witness.check()
        require(owned_visible(pid)==[hwnd] and all(window[key]==val for key,val in describe(hwnd,pid).items()),
                "ZTF_CAPTURE_WINDOW_IDENTITY")
        return geometry(hwnd)

    dc=surface=previous=None
    try:
        box=check()
        width,height=box[2:]
        require(32<=width<=4096 and 32<=height<=2160,"ZTF_CAPTURE_SIZE")
        dc=create_dc(None)
        require(dc,"ZTF_CAPTURE_DC")
        info=BitmapHeader(size=ct.sizeof(BitmapHeader),width=width,height=-height,planes=1,bits=32)
        memory=ct.c_void_p()
        surface=bitmap(dc,ct.byref(info),0,ct.byref(memory),None,0)
        require(surface and memory.value,"ZTF_CAPTURE_BITMAP")
        previous=select(dc,surface)
        require(previous not in (None,ct.c_void_p(-1).value),"ZTF_CAPTURE_SELECT")
        require(render(hwnd,dc,2),"ZTF_CAPTURE_PRINT")
        pixels=ct.string_at(memory,width*height*4)
        require(check()==box,"ZTF_CAPTURE_WINDOW_MOVED")
        return encode_frame(pixels,width,height)
    finally:
        if dc and previous not in (None,ct.c_void_p(-1).value):
            select(dc,previous)
        if surface:
            delete(surface)
        if dc:
            delete_dc(dc)
        witness.close()


def capture_original(window,revalidate,scope):
    require(revalidate()==window,"ZTF_CAPTURE_SCOPE")
    helper=Path(__file__).resolve()
    child=subprocess.run([sys.executable,"-I","-S","-B",str(helper)],input=wire(window),
                         capture_output=True,timeout=4)
    require(child.returncode==0 and not child.stderr and len(child.stdout)<=CAP and
            child.stdout.startswith(PNG),"ZTF_CAPTURE_WORKER")
    require(revalidate()==window,"ZTF_CAPTURE_SCOPE")
    data=child.stdout
    metadata={key:window[key] for key in ("pid","session","creationFiletime","hwnd")}
    metadata.update({key:scope[key] for key in ("reservation","request")})

    def read_frame():
        require(revalidate()==window,"ZTF_CAPTURE_SCOPE")
        return data,dict(metadata)

    return read_frame


if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).parent))
    request=sys.stdin.buffer.read(4097)
    require(0<len(request)<=4096,"ZTF_CAPTURE_REQUEST_SIZE")
    sys.stdout.buffer.write(acquire(json.loads(request)))
