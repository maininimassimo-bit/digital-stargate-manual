"""Own-process Windows service dispatcher. It never installs or configures a service."""
import ctypes as ct
from ctypes import wintypes as w
from threading import Event

NAME="DSGMarsPjsrIssuer"
api=ct.WinDLL("advapi32",use_last_error=True)
MAIN=ct.WINFUNCTYPE(None,w.DWORD,ct.POINTER(w.LPWSTR))
HANDLER=ct.WINFUNCTYPE(w.DWORD,w.DWORD,w.DWORD,ct.c_void_p,ct.c_void_p)
OWN_PROCESS=0x10
START_PENDING,RUNNING,STOP_PENDING,STOPPED=2,4,3,1
ACCEPT_STOP,CONTROL_STOP,CONTROL_INTERROGATE=1,1,4


class Status(ct.Structure):
    _fields_=[(field,w.DWORD) for field in
              ("serviceType","state","controls","winError","serviceError","checkpoint","waitHint")]


class Entry(ct.Structure):
    _fields_=[("name",w.LPWSTR),("main",MAIN)]


for name,args,ret in (
    ("StartServiceCtrlDispatcherW",[ct.POINTER(Entry)],w.BOOL),
    ("RegisterServiceCtrlHandlerExW",[w.LPCWSTR,HANDLER,ct.c_void_p],w.HANDLE),
    ("SetServiceStatus",[w.HANDLE,ct.POINTER(Status)],w.BOOL),
):
    call=getattr(api,name)
    call.argtypes=args
    call.restype=ret


def lifecycle(report,stop,prepare):
    """Report one launch followed by a stop, with a nonzero SCM status on uncertainty."""
    report(START_PENDING,0,0,1,15000)
    failure=0
    try:
        workload=prepare()
        if not callable(workload):
            raise ValueError("PJSR_SERVICE_WORKLOAD")
        if not stop.is_set():
            report(RUNNING,ACCEPT_STOP,0,0,0)
            workload(stop)
            if not stop.is_set():
                raise RuntimeError("PJSR_SERVICE_WORKLOAD_EXIT")
    except Exception:
        failure=1066  # ERROR_SERVICE_SPECIFIC_ERROR
    finally:
        report(STOPPED,0,failure,0,0)
    return failure


def dispatch(prepare):
    stop=Event()
    status_handle=None
    failure=0

    def report(state,controls,error,checkpoint,hint):
        status=Status(OWN_PROCESS,state,controls,error,1 if error==1066 else 0,checkpoint,hint)
        if not api.SetServiceStatus(status_handle,ct.byref(status)):
            raise ct.WinError(ct.get_last_error())

    @HANDLER
    def handler(control,_event,_data,_context):
        if control==CONTROL_INTERROGATE:
            return 0
        if control!=CONTROL_STOP:
            return 120   # ERROR_CALL_NOT_IMPLEMENTED
        if not stop.is_set():
            try:
                report(STOP_PENDING,0,0,1,15000)
            except OSError:
                return 31
            finally:
                stop.set()
        return 0

    @MAIN
    def main(argc,argv):
        nonlocal status_handle,failure
        status_handle=api.RegisterServiceCtrlHandlerExW(NAME,handler,None)
        if not status_handle:
            failure=ct.get_last_error() or 31
            return
        try:
            if argc!=1 or not argv[0] or argv[0].casefold()!=NAME.casefold():
                report(STOPPED,0,87,0,0)
                failure=87
                return
            failure=lifecycle(report,stop,prepare)
        except Exception:
            failure=31
            try:
                report(STOPPED,0,failure,0,0)
            except OSError:
                pass

    table=(Entry*2)(Entry(NAME,main),Entry(None,MAIN()))
    if not api.StartServiceCtrlDispatcherW(table):
        raise ct.WinError(ct.get_last_error())
    return failure
