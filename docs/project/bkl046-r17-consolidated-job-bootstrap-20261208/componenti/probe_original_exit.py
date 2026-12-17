"""Read exit FILETIME through the already captured original Popen handle.

Extends the existing R6 held observation with the exit timestamp required by
the reviewed UI-close contract. No PID lookup, OpenProcess, close or signal.
The new query is accepted only after original identity and exit0 observations.
"""
import ctypes,os,subprocess,threading
from ctypes import wintypes
from .probe_job_process import OriginalJobProcess
def need(ok,why):
    if not ok:raise ValueError('API_PROBE_EXIT_'+why)
class OriginalExitFacts:
    def __init__(self,process,held,held_type):
        need(os.name=='nt' and type(process) is OriginalJobProcess and type(held) is held_type and held._process is process,'ORIGINAL_TYPES')
        self.process=process;self.held=held;self._actor=threading.current_thread();self._identity=held.identity();self._handle=held._handle;self._value=held._handle_value
        self._kernel=ctypes.WinDLL('kernel32',use_last_error=True);self._times=self._kernel.GetProcessTimes
        self._times.argtypes=[wintypes.HANDLE,*([ctypes.POINTER(wintypes.FILETIME)]*4)];self._times.restype=wintypes.BOOL
        self.failed=False;self.first_error=None
    def collect(self):
        try:
            need(not self.failed and threading.current_thread() is self._actor,'ACTOR_OR_STICKY_FAILURE')
            p,h=self.process,self.held
            need(h._process is p and p._handle is self._handle and h._handle is self._handle and h._handle_value==self._value and int(self._handle)==self._value,'ORIGINAL_HANDLE_OBJECTS')
            p.require_normal_exit_eligible()
            identity=h.identity();before=h.observe()
            need(identity==self._identity and before['processObservation']=='HELD_EXITED' and type(before['exitCode']) is int and before['exitCode']==0 and before['identityTrusted'] is True,'ORIGINAL_ZERO_EXIT_REQUIRED')
            times=[wintypes.FILETIME() for _ in range(4)]
            if not self._times(self._value,*(ctypes.byref(t) for t in times)):raise ctypes.WinError(ctypes.get_last_error())
            creation=(times[0].dwHighDateTime<<32)|times[0].dwLowDateTime;exited=(times[1].dwHighDateTime<<32)|times[1].dwLowDateTime
            need(format(creation,'016x')==identity['processCreationFileTime'] and 0<creation<exited<2**64,'ORIGINAL_TIMES')
            need(h.identity()==identity and h.observe()==before and p._handle is self._handle,'ORIGINAL_CHANGED_DURING_TIME_QUERY')
            p.require_normal_exit_eligible()
            return dict(pid=p.pid,creationFiletime=identity['processCreationFileTime'],exitFiletime=str(exited),exitCode=0,identityTrusted=True)
        except BaseException as error:
            if not self.failed:self.first_error=error
            self.failed=True;raise

if __name__=='__main__':raise RuntimeError('DEFINITIONS_ONLY_ORIGINAL_HELD_PROCESS_REQUIRED')
