"""One local message pipe with bounded overlapped I/O for the native witness."""
import _winapi as win
from contextlib import suppress
from math import ceil, isfinite
import re
from time import monotonic

PIPE_REJECT_REMOTE_CLIENTS=0x8
FRAME_LIMIT=4096
WAIT_TIMEOUT=258
ERROR_MORE_DATA=234

def need(ok,error):
    if not ok:
        raise ValueError(error)

def complete(operation,milliseconds):
    """Wait for one kernel operation and drain it before releasing its buffers."""
    try:
        signal=win.WaitForSingleObject(operation.event,milliseconds)
        if signal!=win.WAIT_OBJECT_0:
            with suppress(OSError):
                operation.cancel()
            operation.GetOverlappedResult(True)
            if signal==WAIT_TIMEOUT:
                raise TimeoutError("DECAM_LOCAL_PIPE_TIMEOUT")
            raise OSError("DECAM_LOCAL_PIPE_WAIT")
        size,error=operation.GetOverlappedResult(False)
        return size,error
    except BaseException:
        with suppress(OSError):
            operation.cancel()
        with suppress(OSError):
            operation.GetOverlappedResult(True)
        raise


def wait_until(operation, deadline, guard):
    """Keep the one overlapped request active while verifying lease liveness."""
    while True:
        guard()
        remaining=deadline-monotonic()
        if remaining<=0:
            return None
        signal=win.WaitForSingleObject(operation.event,min(250,ceil(remaining*1000)))
        if signal==WAIT_TIMEOUT:
            continue
        need(signal==win.WAIT_OBJECT_0,"DECAM_LOCAL_PIPE_WAIT")
        result=operation.GetOverlappedResult(False)
        guard()
        return result if monotonic()<deadline else None


def drain(operation):
    with suppress(OSError):
        operation.cancel()
    with suppress(OSError):
        operation.GetOverlappedResult(True)


class LocalPipe:
    """Owns an exclusive pipe for one accepted, kernel-attributed client."""
    def __init__(self,address):
        need(re.fullmatch(r"\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}",address),"DECAM_LOCAL_PIPE_NAME")
        flags=win.PIPE_ACCESS_DUPLEX|win.FILE_FLAG_OVERLAPPED|win.FILE_FLAG_FIRST_PIPE_INSTANCE
        mode=win.PIPE_TYPE_MESSAGE|win.PIPE_READMODE_MESSAGE|PIPE_REJECT_REMOTE_CLIENTS
        self._handle=win.CreateNamedPipe(address,flags,mode,1,FRAME_LIMIT,FRAME_LIMIT,1000,win.NULL)
        self._attempted=False
        self._accept_operation=None
        self._connected=False
        self._raw=None
        self._read_failed=False

    def close(self):
        if self._handle is not None:
            handle,self._handle=self._handle,None
            self._raw=None
            operation,self._accept_operation=self._accept_operation,None
            if operation is not None:
                with suppress(OSError):
                    operation.cancel()
                with suppress(OSError):
                    operation.GetOverlappedResult(True)
            win.CloseHandle(handle)

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self.close()

    def fileno(self):
        need(self._handle is not None and self._connected,"DECAM_LOCAL_PIPE_NOT_CONNECTED")
        return self._handle

    def begin_accept(self):
        """Post the overlapped connect before the client process can start."""
        need(self._handle is not None and not self._attempted,"DECAM_LOCAL_PIPE_ACCEPT")
        self._attempted=True
        self._accept_operation=win.ConnectNamedPipe(self._handle,overlapped=True)

    def accept(self,seconds):
        need(0<seconds<=5,"DECAM_LOCAL_PIPE_ACCEPT")
        return self.accept_until(monotonic()+seconds,lambda:None)

    def accept_until(self, deadline, guard):
        need(not self._read_failed and callable(guard) and isfinite(deadline),"DECAM_LOCAL_PIPE_ACCEPT")
        if not self._attempted:
            self.begin_accept()
        operation,self._accept_operation=self._accept_operation,None
        need(operation is not None,"DECAM_LOCAL_PIPE_ACCEPT")
        try:
            result=wait_until(operation,deadline,guard)
            if result is None:
                raise TimeoutError("DECAM_LOCAL_PIPE_ACCEPT_DEADLINE")
            need(result[1]==0,"DECAM_LOCAL_PIPE_CONNECT")
        except BaseException:
            self._read_failed=True
            drain(operation)
            raise
        self._connected=True
        return self

    def poll(self,seconds):
        need(0<seconds<=5,"DECAM_LOCAL_PIPE_POLL")
        return self.poll_until(monotonic()+seconds, lambda:None)

    def poll_until(self, deadline, guard):
        """Check liveness while a single Windows read remains pending."""
        need(not self._read_failed and self._raw is None and callable(guard) and isfinite(deadline),
             "DECAM_LOCAL_PIPE_POLL")
        operation=None
        try:
            guard()
            if monotonic()>=deadline:
                self._read_failed=True
                return False
            operation,initial=win.ReadFile(self.fileno(),FRAME_LIMIT,overlapped=True)
            result=wait_until(operation,deadline,guard)
            if result is None:
                self._read_failed=True
                return False
            size,error=result
            need(initial!=ERROR_MORE_DATA and error!=ERROR_MORE_DATA,"DECAM_LOCAL_PIPE_FRAME_CAP")
            need(error==0 and 0<size<=FRAME_LIMIT,"DECAM_LOCAL_PIPE_READ")
            raw=operation.getbuffer()
            need(len(raw)==size,"DECAM_LOCAL_PIPE_FRAME_SIZE")
            self._raw=raw
            return True
        except BaseException:
            self._read_failed=True
            raise
        finally:
            if operation is not None and self._read_failed:
                drain(operation)

    def recv_bytes(self,maximum):
        need(type(maximum) is int and self._raw is not None,"DECAM_LOCAL_PIPE_UNREAD")
        raw,self._raw=self._raw,None
        need(len(raw)<=maximum,"DECAM_LOCAL_PIPE_FRAME_CAP")
        return raw

    def send_bytes(self,payload):
        need(type(payload) is bytes and 0<len(payload)<=FRAME_LIMIT,"DECAM_LOCAL_PIPE_REPLY")
        operation,_=win.WriteFile(self.fileno(),payload,overlapped=True)
        size,error=complete(operation,1000)
        need(error==0 and size==len(payload),"DECAM_LOCAL_PIPE_WRITE")
