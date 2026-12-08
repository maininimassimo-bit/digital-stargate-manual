"""Transfer and retain the original Windows lease object in the original parent."""
import ctypes
from ctypes import wintypes as w
import re
import threading

# WindowsFiles is the exact handle/FileId adapter supplied by the release candidate.
from .release_custody import WindowsFiles

_PROCESS_DUP_HANDLE = 0x0040
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_SYNCHRONIZE = 0x00100000
_FILE_READ_ATTRIBUTES = 0x0080
_WAIT_OBJECT_0 = 0
_WAIT_TIMEOUT = 258
_INVALID_HANDLE = ctypes.c_void_p(-1).value


def require(condition, reason):
    if not condition:
        raise RuntimeError("R4_LAUNCH_CUSTODY_" + reason)


class LaunchHandles(WindowsFiles):
    def __init__(self):
        super().__init__()
        dll = ctypes.WinDLL("kernel32", use_last_error=True)
        self.current = self.bind(dll.GetCurrentProcess, [], w.HANDLE)
        self.open_process = self.bind(dll.OpenProcess, [w.DWORD, w.BOOL, w.DWORD], w.HANDLE)
        self.process_id = self.bind(dll.GetProcessId, [w.HANDLE], w.DWORD)
        self.process_times = self.bind(dll.GetProcessTimes, [w.HANDLE] + [ctypes.POINTER(w.FILETIME)] * 4, w.BOOL)
        self.wait = self.bind(dll.WaitForSingleObject, [w.HANDLE, w.DWORD], w.DWORD)
        self.duplicate = self.bind(dll.DuplicateHandle,
                                  [w.HANDLE, w.HANDLE, w.HANDLE, ctypes.POINTER(w.HANDLE), w.DWORD, w.BOOL, w.DWORD],
                                  w.BOOL)
        self.get_flags = self.bind(dll.GetHandleInformation, [w.HANDLE, ctypes.POINTER(w.DWORD)], w.BOOL)

    @staticmethod
    def bind(function, arguments, result):
        function.argtypes = arguments
        function.restype = result
        return function

    def process_identity(self, handle):
        pid = self.process_id(handle)
        stamps = [w.FILETIME() for _ in range(4)]
        if not pid or not self.process_times(handle, *(ctypes.byref(stamp) for stamp in stamps)):
            raise ctypes.WinError(ctypes.get_last_error())
        birth = (stamps[0].dwHighDateTime << 32) | stamps[0].dwLowDateTime
        require(birth > 0, "PROCESS_BIRTH")
        return pid, str(birth)

    def alive(self, handle):
        result = self.wait(handle, 0)
        if result == _WAIT_TIMEOUT:
            return True
        if result == _WAIT_OBJECT_0:
            return False
        raise ctypes.WinError(ctypes.get_last_error())

    def duplicate_into(self, source, target, rights):
        result = w.HANDLE()
        if not self.duplicate(self.current(), source, target, ctypes.byref(result), rights, False, 0):
            raise ctypes.WinError(ctypes.get_last_error())
        require(result.value not in (None, 0, _INVALID_HANDLE), "DUPLICATE_HANDLE")
        return result.value

    def require_private(self, handle):
        flags = w.DWORD()
        if not self.get_flags(handle, ctypes.byref(flags)):
            raise ctypes.WinError(ctypes.get_last_error())
        require(not flags.value & 1, "INHERITABLE_HANDLE")

    def lock_identity(self, handle):
        volume, ident = self.identity(handle)
        return str(volume), ident.hex()


def transfer_launch_custody(lease, original_identity):
    """Call from the custodian after native verification of the original parent."""
    require(lease.handle is not None and lease.claimed, "LEASE_REQUIRED")
    api = LaunchHandles()
    pid = original_identity["pid"]
    expected = pid, str(original_identity["creationFiletime"])
    target = api.open_process(_PROCESS_DUP_HANDLE | _PROCESS_QUERY_LIMITED_INFORMATION | _SYNCHRONIZE,
                              False, pid)
    if not target:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        require(api.process_identity(target) == expected and api.alive(target), "ORIGINAL_PARENT")
        guardian = api.process_identity(api.current())
        require(guardian[0] == lease.record["coordinatorPid"] and guardian[0] != pid, "CUSTODIAN_PID")
        lock = api.lock_identity(lease.handle)
        lock_handle = api.duplicate_into(lease.handle, target, _FILE_READ_ATTRIBUTES)
        guardian_handle = api.duplicate_into(api.current(), target, _PROCESS_QUERY_LIMITED_INFORMATION | _SYNCHRONIZE)
        require(api.alive(target), "ORIGINAL_PARENT_EXITED")
        return {"protocol":"DSG_PI_ORIGINAL_LAUNCH_CUSTODY_V1", "operation":lease.record["operation"],
                "reservation":lease.record["reservation"], "parent":list(expected), "guardian":list(guardian),
                "lock":list(lock), "lockHandle":str(lock_handle), "guardianHandle":str(guardian_handle)}
    finally:
        if not api.close_handle(target):
            raise ctypes.WinError(ctypes.get_last_error())


def parse_handle(text):
    require(type(text) is str and re.fullmatch(r"[1-9][0-9]{0,19}", text), "HANDLE_ENCODING")
    handle = int(text)
    require(handle < _INVALID_HANDLE, "HANDLE_RANGE")
    return handle


class OriginalLaunchCustody:
    """One-shot launch boundary bound to authenticated handoff and independent pins."""

    def __init__(self, packet, *, operation, reservation, guardian, lock):
        self.api = LaunchHandles()
        self.actor = threading.get_ident()
        self.first_error = None
        self.attempted = False
        self.spawned = None
        require(type(packet) is dict and set(packet) == {"protocol","operation","reservation","parent","guardian",
                "lock","lockHandle","guardianHandle"}, "PACKET_SCHEMA")
        require(packet["protocol"] == "DSG_PI_ORIGINAL_LAUNCH_CUSTODY_V1" and packet["operation"] == operation and
                packet["reservation"] == reservation and packet["parent"] == list(self.api.process_identity(self.api.current()))
                and packet["guardian"] == list(guardian) and packet["lock"] == list(lock), "HANDOFF_SCOPE")
        self.lock = (parse_handle(packet["lockHandle"]), lock)
        self.guardian = (parse_handle(packet["guardianHandle"]), guardian)
        require(self.lock[0] != self.guardian[0], "HANDLE_ALIAS")
        self.api.require_private(self.lock[0])
        self.api.require_private(self.guardian[0])
        self.require_live()

    def require_live(self):
        try:
            require(threading.get_ident() == self.actor and self.first_error is None, "ACTOR_OR_STICKY_FAILURE")
            require(self.api.lock_identity(self.lock[0]) == self.lock[1], "LOCK_IDENTITY")
            require(self.api.process_identity(self.guardian[0]) == self.guardian[1], "CUSTODIAN_IDENTITY")
            require(self.api.alive(self.guardian[0]), "CUSTODIAN_EXITED")
        except BaseException as error:
            if self.first_error is None:
                self.first_error = error
            raise

    def spawn_original_once(self, spawn_original, *args):
        try:
            require(not self.attempted, "START_CONSUMED")
            self.attempted = True
            self.require_live()
            self.spawned = spawn_original(*args)
            return self.spawned
        except BaseException as error:
            if self.first_error is None:
                self.first_error = error
            raise

    def verify_after_capture(self, process):
        require(self.attempted and self.spawned is not None and self.spawned is process, "ORIGINAL_START_RESULT")
        self.require_live()


import ctypes as c
from ctypes import wintypes as w
import subprocess

P = c.c_void_p
SIZE = c.c_size_t
kernel = c.WinDLL("kernel32", use_last_error=True)


def bind(name, result, *args):
    function = getattr(kernel, name)
    function.restype, function.argtypes = result, args
    return function


class BasicLimits(c.Structure):
    _fields_ = [
        ("perProcess", c.c_longlong), ("perJob", c.c_longlong), ("flags", w.DWORD),
        ("minimumWorkingSet", SIZE), ("maximumWorkingSet", SIZE), ("activeProcessLimit", w.DWORD),
        ("affinity", SIZE), ("priority", w.DWORD), ("scheduling", w.DWORD),
    ]


class IoCounters(c.Structure):
    _fields_ = [(name, c.c_ulonglong) for name in
                ("readOps", "writeOps", "otherOps", "readBytes", "writeBytes", "otherBytes")]


class ExtendedLimits(c.Structure):
    _fields_ = [
        ("basic", BasicLimits), ("io", IoCounters), ("processLimit", SIZE), ("jobLimit", SIZE),
        ("peakProcess", SIZE), ("peakJob", SIZE),
    ]


class Startup(c.Structure):
    _fields_ = [
        ("cb", w.DWORD), ("reserved", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR),
        *[(n, w.DWORD) for n in ("x", "y", "xSize", "ySize", "xChars", "yChars", "fill", "flags")],
        ("show", w.WORD), ("reservedBytes", w.WORD), ("reservedPointer", P),
        ("stdin", w.HANDLE), ("stdout", w.HANDLE), ("stderr", w.HANDLE),
    ]


class StartupEx(c.Structure):
    _fields_ = [("base", Startup), ("attributes", P)]


class ProcessInfo(c.Structure):
    _fields_ = [("process", w.HANDLE), ("thread", w.HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]


create_job = bind("CreateJobObjectW", w.HANDLE, P, w.LPCWSTR)
set_job = bind("SetInformationJobObject", w.BOOL, w.HANDLE, c.c_int, P, w.DWORD)
query_job = bind("QueryInformationJobObject", w.BOOL, w.HANDLE, c.c_int, P, w.DWORD, c.POINTER(w.DWORD))
init = bind("InitializeProcThreadAttributeList", w.BOOL, P, w.DWORD, w.DWORD, c.POINTER(SIZE))
update = bind("UpdateProcThreadAttribute", w.BOOL, P, w.DWORD, SIZE, P, SIZE, P, c.POINTER(SIZE))
delete = bind("DeleteProcThreadAttributeList", None, P)
create = bind("CreateProcessW", w.BOOL, w.LPCWSTR, w.LPWSTR, P, P, w.BOOL, w.DWORD, P, w.LPCWSTR, P,
              c.POINTER(ProcessInfo))
member = bind("IsProcessInJob", w.BOOL, w.HANDLE, w.HANDLE, c.POINTER(w.BOOL))
close = bind("CloseHandle", w.BOOL, w.HANDLE)
flags = bind("GetHandleInformation", w.BOOL, w.HANDLE, c.POINTER(w.DWORD))
resume = bind("ResumeThread", w.DWORD, w.HANDLE)
exit_code = bind("GetExitCodeProcess", w.BOOL, w.HANDLE, c.POINTER(w.DWORD))


def checked(value):
    if not value:
        raise c.WinError(c.get_last_error())
    return value


def new_job():
    job = checked(create_job(None, None))
    try:
        limits = ExtendedLimits()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        checked(set_job(job, 9, c.byref(limits), c.sizeof(limits)))
        written = ExtendedLimits()
        checked(query_job(job, 9, c.byref(written), c.sizeof(written), None))
        access = w.DWORD()
        checked(flags(job, c.byref(access)))
        if written.basic.flags != 0x2000 or access.value & 1:
            raise RuntimeError("Unexpected job limits or inheritance")
        return job
    except BaseException:
        checked(close(job))
        raise


def spawn_suspended(job, argv, cwd, *, visible=False):
    required = SIZE()
    if init(None, 1, 0, c.byref(required)) or c.get_last_error() != 122 or not required.value:
        raise RuntimeError("Unexpected attribute-list size result")
    attributes = c.create_string_buffer(required.value)
    checked(init(attributes, 1, 0, c.byref(required)))
    handles = (w.HANDLE * 1)(job)
    information = ProcessInfo()
    try:
        checked(update(attributes, 0, 0x0002000D, handles, c.sizeof(handles), None, None))
        startup = StartupEx()
        startup.base.cb = c.sizeof(startup)
        startup.attributes = c.addressof(attributes)
        if visible:
            startup.base.flags = 1  # STARTF_USESHOWWINDOW
            startup.base.show = 1   # SW_SHOWNORMAL
        command = c.create_unicode_buffer(subprocess.list2cmdline(argv))
        # EXTENDED_STARTUPINFO_PRESENT | CREATE_SUSPENDED | CREATE_NO_WINDOW.
        checked(create(argv[0], command, None, None, False, 0x08080004, None, cwd,
                       c.byref(startup), c.byref(information)))
    finally:
        delete(attributes)
    return information


def member_is_bound(process, job):
    result = w.BOOL()
    checked(member(process, job, c.byref(result)))
    return bool(result.value)


def code(process):
    result = w.DWORD()
    checked(exit_code(process, c.byref(result)))
    return result.value

create_event=bind("CreateEventW",w.HANDLE,c.c_void_p,w.BOOL,w.BOOL,w.LPCWSTR)
set_event=bind("SetEvent",w.BOOL,w.HANDLE)
wait_event=bind("WaitForSingleObject",w.DWORD,w.HANDLE,w.DWORD)


def private_event():
    return checked(create_event(None,True,False,None))


def signal(handle):
    checked(set_event(handle))


def require_not_revoked(handle):
    result=wait_event(handle,0)
    if result==0:
        raise RuntimeError("CUSTODIAN_EXECUTION_REVOKED")
    if result!=258:
        if result==0xffffffff:
            raise c.WinError(c.get_last_error())
        raise RuntimeError("CUSTODIAN_REVOCATION_WAIT_UNCERTAIN")

def require_job(condition, reason):
    if not condition:
        raise RuntimeError("ORIGINAL_JOB_" + reason)


class OriginalJobProcess:
    def __init__(self, temporary_job, verify_execution):
        require_job(type(temporary_job) is int and temporary_job > 0 and callable(verify_execution),
                "CUSTODY_REQUIRED")
        self.__job = temporary_job
        self.__surrender_attempted = False
        self.__verify = verify_execution
        self.__actor = threading.get_ident()
        self.__information = None
        self.__attempted = False
        self.__resume_attempted = False
        self.__resumed = False
        self.first_error = None

    @property
    def pid(self):
        return None if self.__information is None else self.__information.pid

    @property
    def _handle(self):
        return self.__handle if self.__information is not None else None

    def _guard(self):
        require_job(threading.get_ident() == self.__actor and self.first_error is None,"ACTOR_OR_STICKY_FAILURE")
        self.__verify()

    def _surrender(self):
        require_job(not self.__surrender_attempted and self.__job is not None,"JOB_SURRENDER_CONSUMED")
        self.__surrender_attempted = True
        checked(close(self.__job))
        self.__job = None

    def create_suspended_once(self, argv, cwd):
        try:
            self._guard()
            require_job(not self.__attempted and self.__job is not None,"START_CONSUMED")
            self.__attempted = True
            self.__information = spawn_suspended(self.__job,argv,cwd,visible=True)
            self.__handle = self.__information.process
            require_job(member_is_bound(self.__handle,self.__job),"JOB_MEMBERSHIP")
            self._surrender()
            self._guard()
            return self
        except BaseException as error:
            if self.first_error is None:
                self.first_error = error
            if self.__job is not None and not self.__surrender_attempted:
                try:
                    self._surrender()
                except BaseException as cleanup:
                    error.add_note(f"ORIGINAL_JOB_SURRENDER: {cleanup!r}")
            raise

    def resume_once(self, held):
        try:
            self._guard()
            require_job(not self.__resume_attempted and self.__job is None and self.__information is not None and
                    held._process is self and held._handle is self.__handle,"ORIGINAL_SUSPENSION_REQUIRED")
            held.verify()
            require_job(held.observe()["processObservation"]=="HELD_RUNNING","ORIGINAL_SUSPENDED_PROCESS_EXITED")
            self._guard()
            self.__resume_attempted = True
            require_job(resume(self.__information.thread)==1,"SUSPENSION_COUNT")
            self.__resumed = True
            self._guard()
        except BaseException as error:
            if self.first_error is None:
                self.first_error = error
            raise

    def require_normal_exit_eligible(self):
        self._guard()
        require_job(self.__resumed and self.__job is None,"NOT_RESUMED_OR_REVOKED")
