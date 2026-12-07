"""Check the Win32 calls used by PCL File against the lab pipe."""
from concurrent.futures import ThreadPoolExecutor
from ctypes import WinDLL, WinError, byref, create_string_buffer, create_unicode_buffer, get_last_error
from ctypes import wintypes as w
from pathlib import Path
import json
import sys
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).parent))
from conferma import PIPE_PREFIX
from pipe_locale import LocalPipe

kernel=WinDLL("kernel32",use_last_error=True)
kernel.CreateFileW.argtypes=(w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE)
kernel.CreateFileW.restype=w.HANDLE
kernel.GetFullPathNameW.argtypes=(w.LPCWSTR,w.DWORD,w.LPWSTR,w.LPVOID)
kernel.GetFullPathNameW.restype=w.DWORD
kernel.ReadFile.argtypes=kernel.WriteFile.argtypes=(w.HANDLE,w.LPVOID,w.DWORD,w.LPDWORD,w.LPVOID)
kernel.ReadFile.restype=kernel.WriteFile.restype=w.BOOL
kernel.CloseHandle.argtypes=(w.HANDLE,)
kernel.CloseHandle.restype=w.BOOL


def client(endpoint):
    handle=kernel.CreateFileW(endpoint,0xC0000000,0,None,3,0x80,None)
    if handle==w.HANDLE(-1).value:
        raise WinError(get_last_error())
    try:
        cap=kernel.GetFullPathNameW(endpoint,0,None,None)
        assert cap>0
        canonical=create_unicode_buffer(cap)
        assert kernel.GetFullPathNameW(endpoint,cap,canonical,None) == len(endpoint)
        assert canonical.value==endpoint
        count=w.DWORD()
        request=create_string_buffer(b"pcl")
        if not kernel.WriteFile(handle,request,3,byref(count),None):
            raise WinError(get_last_error())
        assert count.value==3
        def read(size):
            target=create_string_buffer(size)
            if not kernel.ReadFile(handle,target,size,byref(count),None):
                raise WinError(get_last_error())
            assert count.value==size
            return target.raw
        assert read(4)==b"0003" and read(3)==b"ack"
    finally:
        if not kernel.CloseHandle(handle):
            raise WinError(get_last_error())


endpoint=PIPE_PREFIX+uuid4().hex
with ThreadPoolExecutor(max_workers=1) as tasks, LocalPipe(endpoint) as pipe:
    pipe.begin_accept()
    done=tasks.submit(client,endpoint)
    pipe.accept(4)
    assert pipe.poll(4) and pipe.recv_bytes(16)==b"pcl"
    pipe.send_bytes(b"0003ack")
    done.result(timeout=4)
print(json.dumps(dict(pclWindowsFlags="OK",fullPathPreserved=True,splitReplyRead=True,pixInsightStarted=False)))
