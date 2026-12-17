"""Observe only the Windows process handle owned by the original child object."""
import ctypes
from ctypes import wintypes as w

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

def _api():
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    k.GetProcessId.argtypes=[w.HANDLE]
    k.GetProcessId.restype=w.DWORD
    k.GetProcessTimes.argtypes=[w.HANDLE]+[ctypes.POINTER(w.FILETIME)]*4
    k.GetProcessTimes.restype=w.BOOL
    k.WaitForSingleObject.argtypes=[w.HANDLE,w.DWORD]
    k.WaitForSingleObject.restype=w.DWORD
    k.GetExitCodeProcess.argtypes=[w.HANDLE,ctypes.POINTER(w.DWORD)]
    k.GetExitCodeProcess.restype=w.BOOL
    k.GetCurrentProcess.restype=w.HANDLE
    return k

def _time(raw):
    return int(raw.dwHighDateTime)*2**32+int(raw.dwLowDateTime)

def handle_facts(k,handle):
    pid=int(k.GetProcessId(handle))
    if not pid:
        raise ctypes.WinError(ctypes.get_last_error())
    times=[w.FILETIME() for _ in range(4)]
    if not k.GetProcessTimes(handle,*(ctypes.byref(v) for v in times)):
        raise ctypes.WinError(ctypes.get_last_error())
    result={"pid":pid,"creationFiletime":str(_time(times[0]))}
    status=k.WaitForSingleObject(handle,0)
    require(status in (0,258),"invalid process wait observation")
    if status==0:
        code=w.DWORD()
        if not k.GetExitCodeProcess(handle,ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        result.update(exited=True,exitCode=int(code.value),exitFiletime=str(_time(times[1])))
    else:
        result.update(exited=False,exitCode=None,exitFiletime=None)
    return result

def self_identity():
    k=_api()
    facts=handle_facts(k,k.GetCurrentProcess())
    return {key:facts[key] for key in ("pid","creationFiletime")}

class OriginalHandleWitness:
    def __init__(self,owner):
        child=owner.child
        require(child is not None and hasattr(child,"_handle"),"no original Windows process handle")
        self._owner=owner
        self._child=child
        self._handle_object=child._handle
        self._handle=int(child._handle)
        require(self._handle>0,"invalid process handle")
        self._k=_api()
        facts=handle_facts(self._k,self._handle)
        require(facts["pid"]==child.pid and facts["exited"] is False,"original process was not live at binding")
        self.identity={"pid":facts["pid"],"creationFiletime":facts["creationFiletime"]}

    def _facts(self):
        child=self._child
        require(self._owner.child is child and child._handle is self._handle_object
                and int(child._handle)==self._handle,"original process handle changed")
        facts=handle_facts(self._k,self._handle)
        require({key:facts[key] for key in self.identity}==self.identity
                and child.pid==self.identity["pid"],"original process identity changed")
        return facts

    def verify_ready(self,marker):
        facts=self._facts()
        require(type(marker) is dict and set(marker)==set(self.identity) and marker==self.identity,
                "child readiness belongs to a different process")
        require(facts["exited"] is False,"original process already exited")
        return facts

    def wait(self,timeout):
        observed=self._owner.wait_observation(timeout)
        facts=self._facts()
        require(facts["exitCode"]==observed["exitCode"] and facts["pid"]==observed["pid"],
                "custodian and exact Windows handle disagree")
        return dict(facts,observationExpired=observed["observationExpired"])
