"""Host-wide admission wrapper. Never starts/closes PixInsight itself."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
from datetime import datetime, timezone

ROOT = Path('K:\\DigitalStarGate\\pixinsight-coordination-20261114-r1')
STATE = ROOT / 'state'
MILESTONES = ('BKL-046', 'BKL-049', 'BKL-051')


"""Read-only process inventories for the offline coordinator trial on DSG-Shared."""
import ctypes as ct
from ctypes import wintypes as w
import os
import json
import subprocess
import sys
from contextlib import contextmanager


class Entry(ct.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD),
                ("heap", ct.c_size_t), ("module", w.DWORD), ("threads", w.DWORD),
                ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD),
                ("exe", w.WCHAR * 260)]


class WtsRow(ct.Structure):
    _fields_ = [("session", w.DWORD), ("pid", w.DWORD),
                ("exe", w.LPWSTR), ("sid", ct.c_void_p)]


def insert(rows, pid, name, detail):
    if pid == 0:
        return
    if not name or pid in rows:
        raise RuntimeError("INVALID_PROCESS_ROW")
    rows[pid] = (name.casefold(), detail)


def toolhelp():
    k = ct.WinDLL("kernel32", use_last_error=True)
    k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
    k.CreateToolhelp32Snapshot.restype = w.HANDLE
    k.CloseHandle.argtypes = [w.HANDLE]
    for fn in (k.Process32FirstW, k.Process32NextW):
        fn.argtypes = [w.HANDLE, ct.POINTER(Entry)]
    handle = k.CreateToolhelp32Snapshot(2, 0)
    if handle == w.HANDLE(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        e = Entry()
        e.size = ct.sizeof(e)
        if not k.Process32FirstW(handle, ct.byref(e)):
            raise ct.WinError(ct.get_last_error())
        rows = {}
        while True:
            insert(rows, e.pid, e.exe, e.parent)
            if not k.Process32NextW(handle, ct.byref(e)):
                error = ct.get_last_error()
                if error != 18:
                    raise ct.WinError(error)
                return rows
    finally:
        k.CloseHandle(handle)


def wts():
    api = ct.WinDLL("wtsapi32", use_last_error=True)
    ptr = ct.POINTER(WtsRow)()
    count = w.DWORD()
    api.WTSEnumerateProcessesW.argtypes = [w.HANDLE, w.DWORD, w.DWORD,
                                          ct.POINTER(ct.POINTER(WtsRow)), ct.POINTER(w.DWORD)]
    api.WTSFreeMemory.argtypes = [ct.c_void_p]
    if not api.WTSEnumerateProcessesW(None, 0, 1, ct.byref(ptr), ct.byref(count)):
        raise ct.WinError(ct.get_last_error())
    try:
        rows = {}
        for i in range(count.value):
            e = ptr[i]
            insert(rows, e.pid, e.exe, e.session)
        return rows
    finally:
        api.WTSFreeMemory(ptr)


def validated(first, second):
    if os.getpid() not in first or not any(name == "services.exe" and session == 0
                                           for name, session in second.values()):
        raise RuntimeError("INSUFFICIENT_PROCESS_COVERAGE")
    if first.keys() != second.keys() or any(first[pid][0] != second[pid][0] for pid in first):
        raise RuntimeError("PROCESS_INVENTORIES_DIFFER")
    return first


def inventory():
    result = subprocess.run([sys.executable,"-I","-B","-S","-c",'"""Read-only process inventories for the offline coordinator trial on DSG-Shared."""\nimport ctypes as ct\nfrom ctypes import wintypes as w\nimport os\nimport json\nimport subprocess\nimport sys\nfrom contextlib import contextmanager\n\n\nclass Entry(ct.Structure):\n    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD),\n                ("heap", ct.c_size_t), ("module", w.DWORD), ("threads", w.DWORD),\n                ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD),\n                ("exe", w.WCHAR * 260)]\n\n\nclass WtsRow(ct.Structure):\n    _fields_ = [("session", w.DWORD), ("pid", w.DWORD),\n                ("exe", w.LPWSTR), ("sid", ct.c_void_p)]\n\n\ndef insert(rows, pid, name, detail):\n    if pid == 0:\n        return\n    if not name or pid in rows:\n        raise RuntimeError("INVALID_PROCESS_ROW")\n    rows[pid] = (name.casefold(), detail)\n\n\ndef toolhelp():\n    k = ct.WinDLL("kernel32", use_last_error=True)\n    k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]\n    k.CreateToolhelp32Snapshot.restype = w.HANDLE\n    k.CloseHandle.argtypes = [w.HANDLE]\n    for fn in (k.Process32FirstW, k.Process32NextW):\n        fn.argtypes = [w.HANDLE, ct.POINTER(Entry)]\n    handle = k.CreateToolhelp32Snapshot(2, 0)\n    if handle == w.HANDLE(-1).value:\n        raise ct.WinError(ct.get_last_error())\n    try:\n        e = Entry()\n        e.size = ct.sizeof(e)\n        if not k.Process32FirstW(handle, ct.byref(e)):\n            raise ct.WinError(ct.get_last_error())\n        rows = {}\n        while True:\n            insert(rows, e.pid, e.exe, e.parent)\n            if not k.Process32NextW(handle, ct.byref(e)):\n                error = ct.get_last_error()\n                if error != 18:\n                    raise ct.WinError(error)\n                return rows\n    finally:\n        k.CloseHandle(handle)\n\n\ndef wts():\n    api = ct.WinDLL("wtsapi32", use_last_error=True)\n    ptr = ct.POINTER(WtsRow)()\n    count = w.DWORD()\n    api.WTSEnumerateProcessesW.argtypes = [w.HANDLE, w.DWORD, w.DWORD,\n                                          ct.POINTER(ct.POINTER(WtsRow)), ct.POINTER(w.DWORD)]\n    api.WTSFreeMemory.argtypes = [ct.c_void_p]\n    if not api.WTSEnumerateProcessesW(None, 0, 1, ct.byref(ptr), ct.byref(count)):\n        raise ct.WinError(ct.get_last_error())\n    try:\n        rows = {}\n        for i in range(count.value):\n            e = ptr[i]\n            insert(rows, e.pid, e.exe, e.session)\n        return rows\n    finally:\n        api.WTSFreeMemory(ptr)\n\n\ndef validated(first, second):\n    if os.getpid() not in first or not any(name == "services.exe" and session == 0\n                                           for name, session in second.values()):\n        raise RuntimeError("INSUFFICIENT_PROCESS_COVERAGE")\n    if first.keys() != second.keys() or any(first[pid][0] != second[pid][0] for pid in first):\n        raise RuntimeError("PROCESS_INVENTORIES_DIFFER")\n    return first\n\n\n\nrows = validated(toolhelp(),wts())\nprint(json.dumps([[pid,*row] for pid,row in rows.items()]))\n'],
                            check=True, capture_output=True, text=True, timeout=10,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    pairs = json.loads(result.stdout)
    if not isinstance(pairs,list) or not pairs:
        raise RuntimeError("INVALID_WORKER_RESPONSE")
    rows={}
    for pid,name,parent in pairs:
        if type(pid) is not int or pid<=0 or type(parent) is not int or type(name) is not str:
            raise RuntimeError("INVALID_WORKER_ROW")
        insert(rows,pid,name,parent)
    if os.getpid() not in rows:
        raise RuntimeError("MISSING_GUARDIAN")
    return rows


def scan_pixinsight():
    rows = inventory()
    return [pid for pid, (name, parent) in rows.items() if name == "pixinsight.exe"]


def observed_parent(pid):
    rows = inventory()
    entry = rows.get(pid)
    return {"ProcessId": pid, "ParentProcessId": entry[1]} if entry else None


@contextmanager
def original_caller():
    """Bind the creating parent before publishing LEASE_READY."""
    k = ct.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k.OpenProcess.restype = w.HANDLE
    k.GetCurrentProcess.restype = w.HANDLE
    k.GetProcessTimes.argtypes = [w.HANDLE] + [ct.POINTER(w.FILETIME)] * 4
    k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    k.CloseHandle.argtypes = [w.HANDLE]
    pid = os.getppid()
    handle = k.OpenProcess(0x101000, False, pid)
    if not handle:
        raise ct.WinError(ct.get_last_error())
    def born(h):
        values = [w.FILETIME() for _ in range(4)]
        if not k.GetProcessTimes(h, *(ct.byref(v) for v in values)):
            raise ct.WinError(ct.get_last_error())
        return (values[0].dwHighDateTime << 32) | values[0].dwLowDateTime
    def live_pid():
        if k.WaitForSingleObject(handle, 0) != 258:
            raise RuntimeError("ORIGINAL_CALLER_LOST")
        return pid
    try:
        if born(handle) >= born(k.GetCurrentProcess()) or observed_parent(os.getpid()) != {
                "ProcessId": os.getpid(), "ParentProcessId": pid}:
            raise RuntimeError("ORIGINAL_CALLER_IDENTITY_UNCERTAIN")
        live_pid()
        yield live_pid
    finally:
        k.CloseHandle(handle)


"""Handle-based release for the identity-v2 coordinator candidate."""
from contextlib import ExitStack, contextmanager
import ctypes
from ctypes import wintypes as w
import json
import msvcrt
import os
from pathlib import Path

_READ = 0x80000000
_DELETE = 0x00010000
_READ_ATTRIBUTES = 0x80
_SHARE_READ = 1
_SHARE_WRITE = 2
_OPEN_EXISTING = 3
_OPEN_REPARSE_POINT = 0x00200000
_BACKUP_SEMANTICS = 0x02000000
_DIRECTORY = 0x10
_REPARSE_POINT = 0x400
_FILE_DISPOSITION_INFO = 4
_INVALID_HANDLE = ctypes.c_void_p(-1).value


class FileId(ctypes.Structure):
    _fields_ = [('volume', ctypes.c_ulonglong), ('identifier', ctypes.c_ubyte * 16)]


class BasicInfo(ctypes.Structure):
    _fields_ = [('creation', ctypes.c_longlong), ('access', ctypes.c_longlong),
                ('write', ctypes.c_longlong), ('change', ctypes.c_longlong),
                ('attributes', w.DWORD)]


class StandardInfo(ctypes.Structure):
    _fields_ = [('allocated', ctypes.c_longlong), ('size', ctypes.c_longlong),
                ('links', w.DWORD), ('delete_pending', ctypes.c_ubyte),
                ('directory', ctypes.c_ubyte)]


class DispositionInfo(ctypes.Structure):
    _fields_ = [('delete_file', w.BOOL)]


def need(condition, reason):
    if not condition:
        raise RuntimeError('R4_RELEASE_' + reason)


class WindowsFiles:
    def __init__(self):
        dll = ctypes.WinDLL('kernel32', use_last_error=True)
        self.open_file = dll.CreateFileW
        self.open_file.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
        self.open_file.restype = w.HANDLE
        self.close_handle = dll.CloseHandle
        self.close_handle.argtypes = [w.HANDLE]
        self.close_handle.restype = w.BOOL
        self.get_info = dll.GetFileInformationByHandleEx
        self.get_info.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
        self.get_info.restype = w.BOOL
        self.set_info = dll.SetFileInformationByHandle
        self.set_info.argtypes = self.get_info.argtypes
        self.set_info.restype = w.BOOL

    def open(self, path, access, sharing, flags):
        handle = self.open_file(str(path), access, sharing, None, _OPEN_EXISTING,
                                flags | _OPEN_REPARSE_POINT, None)
        if handle == _INVALID_HANDLE:
            raise ctypes.WinError(ctypes.get_last_error())
        return handle

    def info(self, handle, label, structure):
        data = structure()
        if not self.get_info(handle, label, ctypes.byref(data), ctypes.sizeof(data)):
            raise ctypes.WinError(ctypes.get_last_error())
        return data

    def identity(self, handle):
        info = self.info(handle, 18, FileId)
        result = info.volume, bytes(info.identifier)
        need(result[0] != 0 and any(result[1]), 'FILE_ID')
        return result

    @contextmanager
    def directory(self, path):
        handle = self.open(path, _READ_ATTRIBUTES, _SHARE_READ | _SHARE_WRITE, _BACKUP_SEMANTICS)
        try:
            attributes = self.info(handle, 0, BasicInfo).attributes
            need(attributes & _DIRECTORY and not attributes & _REPARSE_POINT, 'DIRECTORY_ALIAS')
            yield handle
        finally:
            if not self.close_handle(handle):
                raise ctypes.WinError(ctypes.get_last_error())

    @contextmanager
    def reader(self, path, *, delete=False):
        access = _READ | _DELETE if delete else _READ
        handle = self.open(path, access, _SHARE_READ, 0)
        try:
            fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            self.close_handle(handle)
            raise
        with os.fdopen(fd, 'rb') as stream:
            yield handle, stream

    def snapshot(self, handle, stream):
        def metadata():
            basic = self.info(handle, 0, BasicInfo)
            standard = self.info(handle, 1, StandardInfo)
            need(not basic.attributes & (_DIRECTORY | _REPARSE_POINT) and not standard.directory and
                 not standard.delete_pending and standard.links == 1 and 0 < standard.size <= 4096,
                 'RECORD_TYPE_OR_SIZE')
            return (self.identity(handle), basic.creation, basic.write, basic.change,
                    basic.attributes, standard.size)
        before = metadata()
        stream.seek(0)
        raw = stream.read(before[-1] + 1)
        need(len(raw) == before[-1] and metadata() == before, 'RECORD_MUTATED_DURING_READ')
        return before, raw

    def delete_on_close(self, handle):
        disposition = DispositionInfo(True)
        if not self.set_info(handle, _FILE_DISPOSITION_INFO, ctypes.byref(disposition), ctypes.sizeof(disposition)):
            raise ctypes.WinError(ctypes.get_last_error())


class ReleaseRecords:
    """Track only newly written records and retain their identity through checked release."""

    def __init__(self, state, reservation):
        self.state = Path(state)
        self.names = ('active.json', reservation + '-acquired.json', reservation + '-original.json')
        self.receipt = self.state / (reservation + '-released.json')
        self.api = WindowsFiles()
        self.chain = (*reversed(self.state.parents), self.state)
        self.witness = None
        self.records = {}
        self.attempted = False

    @contextmanager
    def directories(self):
        with ExitStack() as stack:
            handles = [stack.enter_context(self.api.directory(path)) for path in self.chain]
            witness = tuple(self.api.identity(handle) for handle in handles)
            if self.witness is None:
                self.witness = witness
            else:
                need(witness == self.witness, 'STATE_DIRECTORY_CHANGED')
            yield witness[-1][0]

    def write(self, name, value):
        need(name in self.names and name not in self.records and not self.attempted, 'WRITE_SLOT')
        path = self.state / name
        raw = json.dumps(value, ensure_ascii=False, indent=2).replace('\n', '\r\n').encode('utf-8')
        with self.directories() as volume:
            with path.open('xb') as written:
                created_id = self.api.identity(msvcrt.get_osfhandle(written.fileno()))
                written.write(raw)
                written.flush()
                os.fsync(written.fileno())
            with self.api.reader(path) as (handle, stream):
                meta, readback = self.api.snapshot(handle, stream)
                need(meta[0] == created_id and created_id[0] == volume and readback == raw, 'WRITE_READBACK')
                self.records[name] = meta, readback

    def release(self, receipt_value, write_receipt, *, execution_check=None):
        need(not self.attempted, 'ALREADY_ATTEMPTED')
        self.attempted = True
        need(set(self.records) == set(self.names), 'INCOMPLETE_BINDING')
        with self.directories(), ExitStack() as records:
            for name in self.names[1:]:
                handle, stream = records.enter_context(self.api.reader(self.state / name))
                need(self.api.snapshot(handle, stream) == self.records[name], 'RECORD_CHANGED:' + name)
            active = self.state / self.names[0]
            with self.api.reader(active, delete=True) as (handle, stream):
                need(self.api.snapshot(handle, stream) == self.records[self.names[0]],
                     'RECORD_CHANGED:active.json')
                # Keep the original receipt-before-delete order. An interrupted or
                # failed delete leaves active.json in place and the gate occupied.
                if execution_check is not None:
                    execution_check()
                write_receipt(self.receipt, receipt_value)
                if execution_check is not None:
                    execution_check()
                self.api.delete_on_close(handle)
            try:
                active.lstat()
            except FileNotFoundError:
                return
            raise RuntimeError('R4_RELEASE_ACTIVE_STILL_PRESENT')



def write_new(path, value):
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())


class Lease:
    """Internal test seam; production CLI uses only the fixed shared STATE."""
    def __init__(self, milestone, operation, state=STATE, scanner=scan_pixinsight, *, checked_release=False):
        if milestone not in MILESTONES or not operation or len(operation) > 160:
            raise ValueError('INVALID_OWNER')
        self.state, self.scanner = Path(state), scanner
        self.record = dict(protocol='DSG_PI_SERIAL_V1', milestone=milestone, operation=operation,
                           reservation=str(uuid.uuid4()), coordinatorPid=os.getpid(),
                           startedUTC=datetime.now(timezone.utc).isoformat())
        self.handle = None
        self.claimed = False
        self.release_records = ReleaseRecords(self.state, self.record['reservation']) if checked_release else None

    def write_record(self, name, value):
        if self.release_records is None:
            write_new(self.state / name, value)
        else:
            self.release_records.write(name, value)

    def acquire(self):
        if self.handle is not None:
            raise RuntimeError('ALREADY_ACQUIRED')
        self.state.mkdir(parents=True, exist_ok=True)
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        kernel.CreateFileW.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.CloseHandle.restype = wintypes.BOOL
        self.kernel = kernel
        handle = kernel.CreateFileW(str(self.state / 'host.lock'), 0xC0000000, 0, None, 4, 0x80, None)
        if handle == ctypes.c_void_p(-1).value:
            raise OSError(ctypes.get_last_error(), 'HOST_BUSY_OR_LOCK_UNAVAILABLE')
        self.handle = handle
        try:
            if (self.state / 'active.json').exists():
                raise RuntimeError('UNRESOLVED_PREVIOUS_RESERVATION_NO_AUTOMATIC_RECOVERY')
            if self.scanner():
                raise RuntimeError('PIXINSIGHT_ALREADY_PRESENT_NO_ADOPTION')
            self.write_record('active.json', self.record)
            self.claimed = True
            self.write_record(self.record['reservation'] + '-acquired.json', self.record)
        except BaseException:
            self.close_handle()
            raise
        return self

    def release_after_exit(self, returncode, *, execution_check=None):
        if self.handle is None or not self.claimed or type(returncode) is not int:
            raise RuntimeError('NO_OWNED_COMPLETED_PARENT')
        if returncode != 0:
            raise RuntimeError('PARENT_FAILED_RESERVATION_RETAINED')
        if self.scanner():
            raise RuntimeError('PIXINSIGHT_STILL_PRESENT_RESERVATION_RETAINED')
        receipt = dict(self.record, parentExitCode=returncode, releasedUTC=datetime.now(timezone.utc).isoformat())
        if self.release_records is None:
            current = json.loads((self.state / 'active.json').read_text(encoding='utf-8'))
            if current != self.record:
                raise RuntimeError('RESERVATION_CHANGED')
            write_new(self.state / (self.record['reservation'] + '-released.json'), receipt)
            (self.state / 'active.json').unlink()
        else:
            self.release_records.release(receipt, write_new, execution_check=execution_check)
        self.claimed = False
        self.close_handle()

    def close_handle(self):
        if self.handle is not None:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def run(milestone, operation, command):
    if not command or not Path(command[0]).is_absolute():
        raise ValueError('ABSOLUTE_ORIGINAL_PARENT_EXECUTABLE_REQUIRED')
    if Path(command[0]).name.lower() == 'pixinsight.exe':
        raise ValueError('WRAP_ORIGINAL_PARENT_NOT_NATIVE_EXECUTABLE')
    lease = Lease(milestone, operation).acquire()
    try:
        # Inherit stdin/stdout/stderr without proxying or manufacturing receipts.
        # Original parent still owns native handles, timeout and all validations.
        child = subprocess.Popen(command, close_fds=True)
        code = child.wait()
        lease.release_after_exit(code)
        return code
    finally:
        # On interruption/failure active.json remains: no expiry/PID stealing.
        # Never signal, adopt, retry or close the original parent/native child.
        lease.close_handle()


class OriginalProcess:
    """Pinned OS handle, no process adoption: newly created child of caller only."""
    def __init__(self, pid, caller_pid, earliest_filetime):
        if type(pid) is not int or pid <= 0:
            raise ValueError('INVALID_ORIGINAL_PID')
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.OpenProcess.restype = wintypes.HANDLE
        k.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        k.GetProcessTimes.restype = wintypes.BOOL
        k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        k.WaitForSingleObject.restype = wintypes.DWORD
        k.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        k.GetExitCodeProcess.restype = wintypes.BOOL
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        k.CloseHandle.restype = wintypes.BOOL
        self.k, self.handle = k, k.OpenProcess(0x101000, False, pid)
        if not self.handle:
            raise OSError(ctypes.get_last_error(), 'ORIGINAL_HANDLE_UNAVAILABLE')
        try:
            values = [wintypes.FILETIME() for _ in range(4)]
            if not k.GetProcessTimes(self.handle, *(ctypes.byref(x) for x in values)):
                raise OSError(ctypes.get_last_error(), 'ORIGINAL_TIMES_UNAVAILABLE')
            creation = (values[0].dwHighDateTime << 32) | values[0].dwLowDateTime
            if creation < earliest_filetime:
                raise RuntimeError('PREEXISTING_PARENT_NO_ADOPTION')
            row = observed_parent(pid)
            if row != {'ProcessId': pid, 'ParentProcessId': caller_pid} or k.WaitForSingleObject(self.handle, 0) != 258:
                raise RuntimeError('NOT_LIVE_NEW_ORIGINAL_CHILD_OF_CALLER')
            self.identity = dict(pid=pid, creationFiletime=creation, callerPid=caller_pid)
        except BaseException:
            self.close()
            raise

    def exit_code(self):
        if self.k.WaitForSingleObject(self.handle, 0) != 0:
            raise RuntimeError('ORIGINAL_PARENT_NOT_EXITED')
        code = wintypes.DWORD()
        if not self.k.GetExitCodeProcess(self.handle, ctypes.byref(code)):
            raise OSError(ctypes.get_last_error(), 'ORIGINAL_EXIT_UNAVAILABLE')
        return int(code.value)

    def close(self):
        if self.handle:
            self.k.CloseHandle(self.handle)
            self.handle = None


"""Transfer and retain the original Windows lease object in the original parent."""
import ctypes
from ctypes import wintypes as w
import re
import threading

# WindowsFiles is the exact handle/FileId adapter supplied by the release candidate.
# WindowsFiles is defined in this same verified source.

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

    def spawn_once(self, spawn_original, *args):
        try:
            require(not self.attempted, "START_CONSUMED")
            self.attempted = True
            self.require_live()
            self.spawned = spawn_original(*args)
            # If loss follows the precondition, preserve both the process object
            # and the duplicate lease through reconciliation. No automatic retry.
            self.require_live()
            return self.spawned
        except BaseException as error:
            if self.first_error is None:
                self.first_error = error
            raise


ARCHIVE_ROOT = Path("O:/dsg-shared-r4-permanent-v3")
ARCHIVE_MEMBERS = {"operation-prefinal.zip": 268435456, "postexit-accounting.json": 1048576}


def archive_root_identity(pin):
    if type(pin) is not str or re.fullmatch(r"[1-9][0-9]{0,19}:[1-9][0-9]{0,38}", pin) is None:
        raise ValueError("ARCHIVE_RELEASE_ROOT_PIN")
    volume, file_id = map(int, pin.split(":"))
    if volume >= 2**64 or file_id >= 2**128:
        raise ValueError("ARCHIVE_RELEASE_ROOT_PIN")
    return volume, file_id.to_bytes(16, "little")


def check_archive_root(files, handle, root_pin):
    if files.identity(handle) != root_pin:
        raise RuntimeError("ARCHIVE_RELEASE_ROOT_MISMATCH")


@contextmanager
def archive_release_custody(root, root_pin, proof, operation, reservation):
    """Match the original parent's archive pins and hold the NTFS objects through commit."""
    from hashlib import sha256

    if (re.fullmatch("[a-f0-9]{32}", operation) is None or
            type(proof) is not dict or set(proof) != {"operation", "reservation", "directory", "records"} or
            proof["operation"] != operation or proof["reservation"] != reservation):
        raise RuntimeError("ARCHIVE_RELEASE_SCOPE")
    folder = Path(root) / ("api-probe-" + operation)
    files = WindowsFiles()
    def pin_identity(handle):
        volume, identity = files.identity(handle)
        return [str(volume), identity.hex()]

    rows = proof["records"]
    if type(rows) is not dict or set(rows) != set(ARCHIVE_MEMBERS):
        raise RuntimeError("ARCHIVE_RELEASE_ROSTER")
    with ExitStack() as stack:
        for directory in (*reversed(folder.parents), folder):
            directory_handle = stack.enter_context(files.directory(directory))
            if directory == root:
                check_archive_root(files,directory_handle,root_pin)
        if pin_identity(directory_handle) != proof["directory"]:
            raise RuntimeError("ARCHIVE_RELEASE_DIRECTORY")
        if {path.name for path in folder.iterdir()} != set(ARCHIVE_MEMBERS):
            raise RuntimeError("ARCHIVE_RELEASE_MEMBER_SET")

        for leaf, limit in ARCHIVE_MEMBERS.items():
            row = rows[leaf]
            if (type(row) is not dict or set(row) != {"identity", "byteLength", "sha256"} or
                    type(row["byteLength"]) is not int or not 0 < row["byteLength"] <= limit or
                    type(row["sha256"]) is not str or re.fullmatch("[a-f0-9]{64}", row["sha256"]) is None):
                raise RuntimeError("ARCHIVE_RELEASE_RECORD_FIELDS")
            handle, stream = stack.enter_context(files.reader(folder / leaf))
            basic = files.info(handle, 0, BasicInfo)
            standard = files.info(handle, 1, StandardInfo)
            if (basic.attributes & (_DIRECTORY | _REPARSE_POINT) or standard.directory or
                    standard.delete_pending or standard.links != 1 or standard.size != row["byteLength"] or
                    pin_identity(handle) != row["identity"]):
                raise RuntimeError("ARCHIVE_RELEASE_FILE_IDENTITY_OR_SIZE")
            digest = sha256()
            count = 0
            remaining = standard.size
            while remaining:
                chunk = stream.read(min(remaining, 1048576))
                if not chunk:
                    raise RuntimeError("ARCHIVE_RELEASE_SHORT_READ")
                digest.update(chunk)
                count += len(chunk)
                remaining -= len(chunk)
            if count != row["byteLength"] or stream.read(1) or digest.hexdigest() != row["sha256"]:
                raise RuntimeError("ARCHIVE_RELEASE_BYTES")
        yield


def serve(milestone, operation, state=STATE, scanner=scan_pixinsight, *, share_launch_custody=False, archive_root=None, archive_pin=None, execution_factory=None):
    # Separate guardian: does not wrap/replace the original child's transport.
    with original_caller() as live_pid:
        return serve_bound(milestone, operation, state, scanner, live_pid, share_launch_custody=share_launch_custody,
                           archive_root=archive_root, archive_pin=archive_pin,
                           execution_factory=execution_factory)

def serve_bound(milestone, operation, state, scanner, live_pid, *, share_launch_custody=False, archive_root=None, archive_pin=None, execution_factory=None):
    if share_launch_custody and (milestone != 'BKL-051' or re.fullmatch('[a-f0-9]{32}', operation) is None):
        raise ValueError('R4_LAUNCH_CUSTODY_OPERATION')
    if archive_root is not None or archive_pin is not None:
        if not share_launch_custody or archive_root is None or archive_pin is None:
            raise ValueError("GUARDIAN_ARCHIVE_BINDING_REQUIRED")
        archive_root = Path(archive_root)
        if not archive_root.is_absolute():
            raise ValueError("GUARDIAN_ARCHIVE_ABSOLUTE_ROOT_REQUIRED")
        archive_pin = archive_root_identity(archive_pin)
        archive_files = WindowsFiles()
        with ExitStack() as ancestry:
            for directory in (*reversed(archive_root.parents), archive_root):
                archive_directory = ancestry.enter_context(archive_files.directory(directory))
            check_archive_root(archive_files,archive_directory,archive_pin)
    if execution_factory is not None and (not callable(execution_factory) or archive_root is None):
        raise ValueError("GUARDIAN_JOB_REQUIRES_SCOPED_ARCHIVE")
    lease = Lease(milestone, operation, state, scanner, checked_release=True).acquire()
    original = None
    execution = None
    failed = None
    try:
        now = wintypes.FILETIME()
        ctypes.WinDLL('kernel32').GetSystemTimeAsFileTime(ctypes.byref(now))
        earliest = (now.dwHighDateTime << 32) | now.dwLowDateTime
        ready = dict(status='LEASE_READY', reservation=lease.record['reservation'])
        if share_launch_custody:
            handles = LaunchHandles()
            ready.update(guardian=list(handles.process_identity(handles.current())),
                         lock=list(handles.lock_identity(lease.handle)))
        print(json.dumps(ready), flush=True)
        def receive(expected):
            line = sys.stdin.buffer.readline(2049)
            if not line.endswith(b'\n') or len(line) > 2048:
                raise RuntimeError('GUARDIAN_INPUT_LOST_OR_OVERSIZE')
            value = json.loads(line)
            if not isinstance(value, dict) or value.get('command') != expected:
                raise RuntimeError('GUARDIAN_SEQUENCE_ERROR')
            return value
        value = receive('BIND_ORIGINAL')
        if set(value) != {'command', 'pid', 'creationFiletime'}:
            raise RuntimeError('GUARDIAN_BIND_FIELDS')
        original = OriginalProcess(value['pid'], live_pid(), earliest)
        live_pid()
        if value['creationFiletime'] != str(original.identity['creationFiletime']):
            raise RuntimeError('LAUNCH_HANDLE_IDENTITY_MISMATCH')
        lease.write_record(lease.record['reservation'] + '-original.json', original.identity)
        bound = dict(original.identity, status='ORIGINAL_BOUND', creationFiletime=str(original.identity['creationFiletime']))
        if share_launch_custody:
            bound['launchCustody'] = transfer_launch_custody(lease, original.identity)
        if execution_factory is not None:
            packet = bound['launchCustody']
            execution = execution_factory(operation=operation,reservation=lease.record['reservation'],
                                          guardian=tuple(packet['guardian']))
            api = LaunchHandles()
            parent = api.open_process(0x101040,False,original.identity['pid'])
            if not parent:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                packet['jobCustody'] = execution.transfer(api,parent,tuple(packet['parent']))
            finally:
                if not api.close_handle(parent):
                    raise ctypes.WinError(ctypes.get_last_error())
        print(json.dumps(bound), flush=True)
        request = receive('RELEASE')
        if archive_root is None:
            if request != {'command': 'RELEASE'}:
                raise RuntimeError('GUARDIAN_RELEASE_FIELDS')
            live_pid()
            lease.release_after_exit(original.exit_code())
            print(json.dumps(dict(status='LEASE_RELEASED')), flush=True)
        else:
            if set(request) != {'command', 'archiveProof'}:
                raise RuntimeError('GUARDIAN_ARCHIVE_PROOF_REQUIRED')
            with archive_release_custody(archive_root, archive_pin, request['archiveProof'], operation, lease.record['reservation']):
                live_pid()
                if execution is None:
                    lease.release_after_exit(original.exit_code())
                else:
                    execution.require_running()
                    lease.release_after_exit(original.exit_code(),execution_check=execution.require_running)
                print(json.dumps(dict(status='LEASE_RELEASED')), flush=True)
        return 0
    except BaseException as error:
        failed = error
        raise
    finally:
        try:
            if execution is not None:
                try:
                    execution.close()
                except BaseException as cleanup:
                    if failed is None:
                        raise
                    failed.add_note(f"GUARDIAN_JOB_CLOSE: {cleanup!r}")
        finally:
            if original is not None:
                original.close()
            lease.close_handle()


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--milestone', choices=MILESTONES, required=True)
    parser.add_argument('--operation', required=True)
    parser.add_argument('--guardian', action='store_true')
    parser.add_argument('--identity-v2', action='store_true')
    parser.add_argument('--launch-custody-v1', action='store_true')
    parser.add_argument('--archive-root-id-v1')
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not args.guardian or not args.identity_v2:
        raise ValueError('REVIEWED_IDENTITY_GUARDIAN_REQUIRED_BEFORE_LEASE')
    if args.guardian:
        if command:
            raise ValueError('GUARDIAN_HAS_NO_CHILD_COMMAND')
        if args.archive_root_id_v1 is not None:
            if (not args.launch_custody_v1 or args.milestone != 'BKL-051' or
                    re.fullmatch('[a-f0-9]{32}', args.operation) is None):
                raise ValueError("GUARDIAN_ARCHIVE_MODE_SCOPE")
            archive_root_identity(args.archive_root_id_v1)
            return serve(args.milestone, args.operation, share_launch_custody=True,
                         archive_root=ARCHIVE_ROOT, archive_pin=args.archive_root_id_v1)
        return serve(args.milestone, args.operation, share_launch_custody=args.launch_custody_v1)
    return run(args.milestone, args.operation, command)


if __name__ == '__main__':
    if sys.argv[1:] == ['--snapshot-only']:
        rows = validated(toolhelp(), wts())
        print(json.dumps([[pid,*row] for pid,row in rows.items()]))
    else:
        sys.exit(main())
