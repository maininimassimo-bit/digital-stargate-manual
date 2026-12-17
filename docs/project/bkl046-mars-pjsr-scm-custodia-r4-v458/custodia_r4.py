"""Hold the existing R4 lock and retained records for administrative readback."""
from contextlib import ExitStack, contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import msvcrt
import os
from pathlib import Path
import re
from socket import gethostname
import stat


STATE = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state")
RESERVATION = "4cbfc473-7bd6-4314-a58c-92728127a9e8"
PINS = {
    "active.json": "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a",
    RESERVATION+"-acquired.json": "8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a",
    RESERVATION+"-original.json": "a716bdb51c7778d0f0da27c00de5b9d12f0892ebe58e96cb3e8bb4410b02eaf7",
}
STATE_ID = (14048064587316610943, 562949953421365, 1795438225280111700)
LOCK_ID = (14048064587316610943, 3377699720527950, 1795449251674682700)
FILEID_INFO_CLASS = 18
INVALID = ct.c_void_p(-1).value
kernel = ct.WinDLL("kernel32", use_last_error=True)


class FileId(ct.Structure):
    _fields_ = [("volume", ct.c_uint64), ("identifier", ct.c_ubyte * 16)]


kernel.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ct.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
kernel.CreateFileW.restype = w.HANDLE
kernel.CloseHandle.argtypes = [w.HANDLE]
kernel.CloseHandle.restype = w.BOOL
kernel.GetFileInformationByHandleEx.argtypes = [w.HANDLE, ct.c_int, ct.c_void_p, w.DWORD]
kernel.GetFileInformationByHandleEx.restype = w.BOOL


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def path_identity(path, directory):
    s = path.lstat()
    kind = stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode) and s.st_nlink == 1
    need(kind and not s.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, "R4_CUSTODY_OBJECT")
    return (s.st_dev, s.st_ino, s.st_birthtime_ns)


def handle_id(handle):
    value = FileId()
    if not kernel.GetFileInformationByHandleEx(handle, FILEID_INFO_CLASS, ct.byref(value), ct.sizeof(value)):
        raise ct.WinError(ct.get_last_error())
    return value.volume, int.from_bytes(value.identifier, "little")


@contextmanager
def hold(path, directory, access, sharing):
    initial = path_identity(path, directory)
    flags = 0x00200000 | (0x02000000 if directory else 0)
    handle = kernel.CreateFileW(str(path), access, sharing, None, 3, flags, None)
    if handle == INVALID:
        raise ct.WinError(ct.get_last_error())
    try:
        verify_identity(path, directory, initial, handle)
        yield handle, initial
        verify_identity(path, directory, initial, handle)
    finally:
        kernel.CloseHandle(handle)


def verify_identity(path, directory, initial, handle):
    need(handle_id(handle) == initial[:2] and path_identity(path, directory) == initial, "R4_CUSTODY_IDENTITY")


def record_digest(handle):
    # Duplicate so the CRT owns a separate handle, preserving the held original.
    duplicate = w.HANDLE()
    current = kernel.GetCurrentProcess()
    if not kernel.DuplicateHandle(current, handle, current, ct.byref(duplicate), 0, False, 2):
        raise ct.WinError(ct.get_last_error())
    try:
        fd = msvcrt.open_osfhandle(duplicate.value, os.O_RDONLY | os.O_BINARY)
    except OSError:
        kernel.CloseHandle(duplicate)
        raise
    with os.fdopen(fd, "rb") as stream:
        stream.seek(0)
        data = stream.read(8193)
        need(0 < len(data) <= 8192, "R4_CUSTODY_RECORD_SIZE")
    return sha256(data).hexdigest()


kernel.GetCurrentProcess.argtypes = []
kernel.GetCurrentProcess.restype = w.HANDLE
kernel.DuplicateHandle.argtypes = [w.HANDLE, w.HANDLE, w.HANDLE, ct.POINTER(w.HANDLE), w.DWORD, w.BOOL, w.DWORD]
kernel.DuplicateHandle.restype = w.BOOL


def require_absent(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return
    raise ValueError("R4_CUSTODY_RELEASE_PRESENT")


@contextmanager
def retained_scope(state, state_id, lock_id, pins, reservation):
    """Call after taking the administrative lock, before any SCM transition."""
    state = Path(state)
    need(state.is_absolute() and not state.drive.startswith("\\")
         and re.fullmatch(r"[a-f0-9-]{36}", reservation), "R4_CUSTODY_SCOPE")
    names = ("active.json", reservation+"-acquired.json", reservation+"-original.json")
    need(set(pins) == set(names) and all(re.fullmatch(r"[a-f0-9]{64}", pins[name]) for name in names)
         and pins[names[0]] == pins[names[1]], "R4_CUSTODY_PINS")
    lock = state / "host.lock"
    release = state / (reservation+"-released.json")
    with ExitStack() as stack:
        directories = {}
        for folder in (*reversed(state.parents), state):
            # FILE_LIST_DIRECTORY | FILE_READ_ATTRIBUTES, share read and write but prevent rename.
            directories[folder] = stack.enter_context(hold(folder, True, 0x81, 3))
        need(directories[state][1] == state_id, "R4_CUSTODY_STATE_PIN")
        # No write access, OPEN_EXISTING, no sharing, no use of OPEN_ALWAYS.
        locked = stack.enter_context(hold(lock, False, 0x80000000, 0))
        need(locked[1] == lock_id, "R4_CUSTODY_LOCK_PIN")
        require_absent(release)
        files = {state / name: stack.enter_context(hold(state / name, False, 0x80000000, 1))
                 for name in names}

        active = True

        def verify():
            need(active, "R4_CUSTODY_SCOPE_CLOSED")
            for path, (handle, identity) in directories.items():
                verify_identity(path, True, identity, handle)
            verify_identity(lock, False, locked[1], locked[0])
            require_absent(release)
            for path, (handle, identity) in files.items():
                verify_identity(path, False, identity, handle)
                need(record_digest(handle) == pins[path.name], "R4_CUSTODY_RECORD_PIN")
            require_absent(release)
            return pins["active.json"]

        try:
            verify()
            yield verify
            verify()
        finally:
            active = False


@contextmanager
def production_scope():
    need(gethostname().upper() == "DSG-SHARED" and
         Path(__file__).parent.resolve() == Path("C:/Program Files/DSG-MARS-PJSR-Transition"), "R4_CUSTODY_PRODUCTION_SCOPE")
    with retained_scope(STATE, STATE_ID, LOCK_ID, PINS, RESERVATION) as verify:
        yield verify

