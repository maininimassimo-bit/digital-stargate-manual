"""Win32 job-backed creation for the isolated process witness."""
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
