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
