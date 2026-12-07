"""One local message pipe with bounded overlapped I/O for the native witness."""
import _winapi as win
from contextlib import suppress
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

class LocalPipe:
    """Owns an exclusive pipe for one accepted, kernel-attributed client."""
    def __init__(self,address,security_attributes=win.NULL,*,client=False):
        need(re.fullmatch(r"\\\\\.\\pipe\\BKL046-MARS-PIPE-[0-9a-f]{32}",address),"DECAM_LOCAL_PIPE_NAME")
        flags=win.PIPE_ACCESS_DUPLEX|win.FILE_FLAG_OVERLAPPED|win.FILE_FLAG_FIRST_PIPE_INSTANCE
        mode=win.PIPE_TYPE_MESSAGE|win.PIPE_READMODE_MESSAGE|PIPE_REJECT_REMOTE_CLIENTS
        if client:
            # SECURITY_IDENTIFICATION prevents the peer from impersonating this client.
            self._handle=win.CreateFile(address,0x12018b,0,win.NULL,win.OPEN_EXISTING,
                                        win.FILE_FLAG_OVERLAPPED|0x110000,win.NULL)
            try:
                win.SetNamedPipeHandleState(self._handle,win.PIPE_READMODE_MESSAGE,None,None)
            except BaseException:
                win.CloseHandle(self._handle)
                raise
        else:
            self._handle=win.CreateNamedPipe(address,flags,mode,1,FRAME_LIMIT,FRAME_LIMIT,1000,security_attributes)
        self._attempted=False
        self._accept_operation=None
        self._connected=client
        self._raw=None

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
        if not self._attempted:
            self.begin_accept()
        operation,self._accept_operation=self._accept_operation,None
        need(operation is not None,"DECAM_LOCAL_PIPE_ACCEPT")
        _,error=complete(operation,round(seconds*1000))
        need(error==0,"DECAM_LOCAL_PIPE_CONNECT")
        self._connected=True
        return self

    def accept_until(self, deadline, check):
        """Wait for a posted connect without cancelling it at every poll interval."""
        need(self._accept_operation is not None,"DECAM_LOCAL_PIPE_ACCEPT")
        operation=self._accept_operation
        while True:
            check()
            left=deadline-monotonic()
            if left<0.001:
                raise TimeoutError("DECAM_LOCAL_PIPE_TIMEOUT")
            signal=win.WaitForSingleObject(operation.event,round(min(left,0.1)*1000))
            if signal==WAIT_TIMEOUT:
                continue
            need(signal==win.WAIT_OBJECT_0,"DECAM_LOCAL_PIPE_WAIT")
            _,error=operation.GetOverlappedResult(False)
            need(error==0,"DECAM_LOCAL_PIPE_CONNECT")
            self._accept_operation=None
            self._connected=True
            return self
    def read_until(self, deadline, check):
        """Keep one overlapped read pending while revalidating the source."""
        need(self._raw is None,"DECAM_LOCAL_PIPE_POLL")
        operation,initial=win.ReadFile(self.fileno(),FRAME_LIMIT,overlapped=True)
        try:
            while True:
                check()
                left=deadline-monotonic()
                if left<0.001:
                    raise TimeoutError("DECAM_LOCAL_PIPE_TIMEOUT")
                signal=win.WaitForSingleObject(operation.event,round(min(left,0.2)*1000))
                if signal==WAIT_TIMEOUT:
                    continue
                need(signal==win.WAIT_OBJECT_0,"DECAM_LOCAL_PIPE_WAIT")
                size,error=operation.GetOverlappedResult(False)
                need(initial!=ERROR_MORE_DATA and error!=ERROR_MORE_DATA,"DECAM_LOCAL_PIPE_FRAME_CAP")
                need(error==0 and 0<size<=FRAME_LIMIT,"DECAM_LOCAL_PIPE_READ")
                raw=operation.getbuffer()
                need(len(raw)==size,"DECAM_LOCAL_PIPE_FRAME_SIZE")
                check()
                return raw
        except BaseException:
            with suppress(OSError):
                operation.cancel()
            with suppress(OSError):
                operation.GetOverlappedResult(True)
            raise

    def poll(self,seconds):
        need(self._raw is None and 0<seconds<=5,"DECAM_LOCAL_PIPE_POLL")
        operation,initial=win.ReadFile(self.fileno(),FRAME_LIMIT,overlapped=True)
        try:
            size,error=complete(operation,round(seconds*1000))
        except TimeoutError:
            return False
        need(initial!=ERROR_MORE_DATA and error!=ERROR_MORE_DATA,"DECAM_LOCAL_PIPE_FRAME_CAP")
        need(error==0 and 0<size<=FRAME_LIMIT,"DECAM_LOCAL_PIPE_READ")
        raw=operation.getbuffer()
        need(len(raw)==size,"DECAM_LOCAL_PIPE_FRAME_SIZE")
        self._raw=raw
        return True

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