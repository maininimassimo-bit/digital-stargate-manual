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
STATE = ROOT / 'state-v2'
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


def identity_record(identity):
    return [str(identity[0]), identity[1].hex()]


def release_record_pin(meta, raw):
    from hashlib import sha256
    return dict(identity=identity_record(meta[0]), byteLength=len(raw), sha256=sha256(raw).hexdigest())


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

    def record_binding(self, lock_handle):
        need(self.witness is not None and set(self.records) == set(self.names), 'INCOMPLETE_BINDING')
        return dict(state=[identity_record(value) for value in self.witness],
                    lock=identity_record(self.api.identity(lock_handle)),
                    records={name: release_record_pin(*self.records[name]) for name in self.names[1:]})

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


F06_OPERATION = "05664aa9514d4debb235d72284e00693"


def guarded_release_required(operation):
    return operation.strip().casefold() == F06_OPERATION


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
        self.registry = ExitStack()
        self.release_records = ReleaseRecords(self.state, self.record['reservation']) if checked_release else None

    def write_record(self, name, value):
        if self.release_records is None:
            write_new(self.state / name, value)
        else:
            self.release_records.write(name, value)

    def acquire(self, *, registry_scope=None):
        if guarded_release_required(self.record['operation']):
            raise RuntimeError('F06_GUARDED_RELEASE_REQUIRED')
        if registry_scope is None:
            raise RuntimeError('R4_REGISTRY_BINDING_REQUIRED')
        if self.handle is not None:
            raise RuntimeError('ALREADY_ACQUIRED')
        self.files = WindowsFiles()
        try:
            verify_lock = self.registry.enter_context(registry_scope(self.state))
            self.handle = self.files.open(self.state / 'host.lock', 0xC0000000, 0, 0)
            verify_lock(self.handle)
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

    def release_after_exit(self, returncode, *, execution_check=None, archive_proof=None):
        if self.handle is None or not self.claimed or type(returncode) is not int:
            raise RuntimeError('NO_OWNED_COMPLETED_PARENT')
        if returncode != 0:
            raise RuntimeError('PARENT_FAILED_RESERVATION_RETAINED')
        if self.scanner():
            raise RuntimeError('PIXINSIGHT_STILL_PRESENT_RESERVATION_RETAINED')
        receipt = dict(self.record, parentExitCode=returncode, releasedUTC=datetime.now(timezone.utc).isoformat())
        if archive_proof is not None:
            if self.release_records is None:
                raise RuntimeError("ARCHIVE_RELEASE_CHECKED_REGISTRY_REQUIRED")
            receipt["archiveProof"] = archive_proof
            receipt["stateProof"] = self.release_records.record_binding(self.handle)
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
        try:
            if self.handle is not None:
                if not self.files.close_handle(self.handle):
                    raise ctypes.WinError(ctypes.get_last_error())
                self.handle = None
        finally:
            self.registry.close()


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

    def poll_exit_code(self):
        state = self.k.WaitForSingleObject(self.handle,0)
        if state == 258:
            return None
        if state != 0:
            raise RuntimeError("ORIGINAL_PARENT_WAIT_UNCERTAIN")
        return self.exit_code()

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
ARCHIVE_COMMIT = "archive-commit.json"
ARCHIVE_MEMBERS = {"operation-prefinal.zip": 268435456, "postexit-accounting.json": 1048576,
                   ARCHIVE_COMMIT: 4096}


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

        marker = bytearray()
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
                if leaf == ARCHIVE_COMMIT:
                    marker.extend(chunk)
                count += len(chunk)
                remaining -= len(chunk)
            if count != row["byteLength"] or stream.read(1) or digest.hexdigest() != row["sha256"]:
                raise RuntimeError("ARCHIVE_RELEASE_BYTES")
        expected_commit = dict(protocol="DSG_CAL_API_ARCHIVE_COMMIT_V1", operation=operation,
                               reservation=reservation, directory=proof["directory"],
                               records={leaf: row for leaf, row in rows.items() if leaf != ARCHIVE_COMMIT})
        expected = (json.dumps(expected_commit, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")
        if marker != expected:
            raise RuntimeError("ARCHIVE_RELEASE_COMMIT_BINDING")
        yield


def serve(milestone, operation, state=STATE, scanner=scan_pixinsight, *, share_launch_custody=False, archive_root=None, archive_pin=None, execution_factory=None, registry_scope=None):
    # Separate guardian: does not wrap/replace the original child's transport.
    with original_caller() as live_pid:
        return serve_bound(milestone, operation, state, scanner, live_pid, share_launch_custody=share_launch_custody,
                           archive_root=archive_root, archive_pin=archive_pin,
                           execution_factory=execution_factory, registry_scope=registry_scope)

def serve_bound(milestone, operation, state, scanner, live_pid, *, share_launch_custody=False, archive_root=None, archive_pin=None, execution_factory=None, registry_scope=None):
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
    lease = Lease(milestone, operation, state, scanner, checked_release=True).acquire(
        registry_scope=registry_scope)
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
                                          guardian=tuple(packet['guardian']),original_exit=original.poll_exit_code)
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
                    lease.release_after_exit(original.exit_code(), archive_proof=request["archiveProof"])
                else:
                    execution.require_running()
                    lease.release_after_exit(original.exit_code(),execution_check=execution.require_running,
                                             archive_proof=request["archiveProof"])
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


def spawn_suspended(job, argv, cwd):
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

from dataclasses import dataclass
import datetime as dt
import re
import time

UTC = dt.timezone.utc
NS = 1000000000
RULE = "DSG_PI_ORIGINAL_EXECUTION_BUDGET_ANCHOR_V1"


def need_budget(ok, reason):
    if not ok:
        raise ValueError("R4_BUDGET_ANCHOR_" + reason)


def utc_now():
    return dt.datetime.now(UTC)


def format_utc(value):
    need_budget(type(value) is dt.datetime and value.tzinfo is UTC,"UTC")
    return value.isoformat(timespec="microseconds").replace("+00:00","Z")


def utc(text):
    need_budget(type(text) is str and
         re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z",text) is not None,"UTC_ENCODING")
    value=dt.datetime.fromisoformat(text)
    need_budget(format_utc(value)==text,"UTC_CANONICAL")
    return value


def ns(text):
    need_budget(type(text) is str and re.fullmatch(r"[1-9][0-9]{0,18}",text) is not None,"COUNTER_ENCODING")
    result=int(text)
    need_budget(result<2**63,"COUNTER_RANGE")
    return result


@dataclass(frozen=True)
class Anchor:
    operation: str
    reservation: str
    guardian: tuple
    origin_ns: int
    origin_wall: dt.datetime
    seconds: int

    @property
    def deadline_ns(self):
        return self.origin_ns+self.seconds*NS

    @property
    def wall_deadline(self):
        return (self.origin_wall+dt.timedelta(seconds=self.seconds)).replace(microsecond=0)

    def packet(self):
        return dict(protocol=RULE,operation=self.operation,reservation=self.reservation,
                    guardian=list(self.guardian),originNs=str(self.origin_ns),
                    originUtc=format_utc(self.origin_wall),seconds=self.seconds)

    def left_ns(self, now_ns, now_utc):
        need_budget(type(now_ns) is int and self.origin_ns<=now_ns<2**63,"LIVE_COUNTER")
        need_budget(type(now_utc) is dt.datetime and now_utc.tzinfo is UTC and now_utc>=self.origin_wall,"LIVE_UTC")
        delta=self.wall_deadline-now_utc
        utc_left=((delta.days*86400+delta.seconds)*NS+delta.microseconds*1000)
        return min(self.deadline_ns-now_ns,utc_left)


def from_packet(packet, *, operation, reservation, guardian, reviewed_seconds):
    need_budget(type(packet) is dict and set(packet)=={"protocol","operation","reservation","guardian",
          "originNs","originUtc","seconds"},"SCHEMA")
    need_budget(type(operation) is str and re.fullmatch(r"[a-f0-9]{32}",operation) is not None and
         type(reservation) is str and re.fullmatch(r"[a-f0-9-]{36}",reservation) is not None and
         type(guardian) is tuple and len(guardian)==2 and type(guardian[0]) is int and guardian[0]>0,
         "SCOPE_SHAPE")
    ns(guardian[1])
    need_budget(packet["protocol"]==RULE and packet["operation"]==operation and
         packet["reservation"]==reservation and type(packet["guardian"]) is list and
         len(packet["guardian"])==2 and type(packet["guardian"][0]) is int and
         packet["guardian"]==list(guardian),"ORIGINAL_SCOPE")
    need_budget(type(reviewed_seconds) is int and 1<=reviewed_seconds<=3600 and
         type(packet["seconds"]) is int and packet["seconds"]==reviewed_seconds,"REVIEWED_DURATION")
    value=Anchor(operation,reservation,guardian,ns(packet["originNs"]),utc(packet["originUtc"]),reviewed_seconds)
    need_budget(value.origin_ns % NS == 0 and value.deadline_ns<2**63,"CONSERVATIVE_COUNTER_GRID")
    return value


def capture(*, operation,reservation,guardian,reviewed_seconds, monotonic_ns=time.monotonic_ns,wall=utc_now):
    # The counter is sampled first so capturing the wall clock cannot extend it.
    start=(monotonic_ns()//NS)*NS
    wall_start=wall()
    anchor=from_packet(dict(protocol=RULE,operation=operation,reservation=reservation,guardian=list(guardian),
                            originNs=str(start),originUtc=format_utc(wall_start),seconds=reviewed_seconds),
                       operation=operation,reservation=reservation,guardian=guardian,
                       reviewed_seconds=reviewed_seconds)
    need_budget(anchor.left_ns(monotonic_ns(),wall())>0,"EXPIRED_AT_CAPTURE")
    return anchor


def attach_to_parent(anchor, budget_type, *, monotonic_ns=time.monotonic_ns, wall=utc_now):
    need_budget(anchor.left_ns(monotonic_ns(),wall())>0,"EXPIRED_BEFORE_PARENT")
    first_counter=True
    first_wall=True

    def counter():
        nonlocal first_counter
        if first_counter:
            first_counter=False
            return anchor.origin_ns/NS
        return monotonic_ns()/NS

    def clock():
        nonlocal first_wall
        if first_wall:
            first_wall=False
            return anchor.origin_wall
        return wall()

    budget=budget_type(anchor.seconds,monotonic=counter,wall=clock)
    need_budget(not first_counter and not first_wall and
         budget.origin_monotonic==anchor.origin_ns/NS and
         budget.deadline_monotonic==(anchor.origin_ns/NS)+anchor.seconds and
         budget.deadline_utc==anchor.wall_deadline.strftime("%Y-%m-%dT%H:%M:%SZ"),"PARENT_BUDGET_CHANGED")
    budget.require_running()
    return budget

class GuardianObserver:
    """Track deadline and clock reversal across successive custodian observations."""

    def __init__(self, anchor, *, monotonic_ns=time.monotonic_ns, wall=utc_now):
        self.anchor=anchor
        self.monotonic_ns=monotonic_ns
        self.wall=wall
        self.last_counter=anchor.origin_ns
        self.last_wall=anchor.origin_wall
        self.failed=None

    def remaining_ns(self):
        if self.failed is not None:
            raise self.failed
        try:
            counter=self.monotonic_ns()
            wall=self.wall()
            need_budget(self.last_counter<=counter and self.last_wall<=wall,"CLOCK_REVERSED")
            remaining=self.anchor.left_ns(counter,wall)
            self.last_counter=counter
            self.last_wall=wall
            need_budget(remaining>0,"GUARDIAN_EXPIRED")
            return remaining
        except BaseException as error:
            self.failed=error
            raise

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

class JobAccounting(c.Structure):
    _fields_ = [
        ("timeUser", c.c_longlong), ("timeKernel", c.c_longlong),
        ("periodUser", c.c_longlong), ("periodKernel", c.c_longlong),
        ("pageFaults", w.DWORD), ("totalProcesses", w.DWORD),
        ("activeProcesses", w.DWORD), ("terminatedProcesses", w.DWORD),
    ]


def active_job_count(job):
    counts=JobAccounting()
    checked(query_job(job,1,c.byref(counts),c.sizeof(counts),None))
    return counts.activeProcesses


class GuardianExecution:
    def __init__(self, *, operation, reservation, guardian, seconds, original_exit, observer_factory=GuardianObserver):
        self.anchor = capture(operation=operation, reservation=reservation, guardian=guardian,
                              reviewed_seconds=seconds)
        self.observer = observer_factory(self.anchor)
        self.original_exit = original_exit
        self.parent_exit = None
        self.job = new_job()
        try:
            self.event = private_event()
        except BaseException as error:
            try:
                self._close_job()
            except BaseException as cleanup:
                error.add_note(repr(cleanup))
            raise
        self.signalled = False
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.expired = None
        self.thread = threading.Thread(target=self._watch, daemon=True)
        try:
            self.thread.start()
        except BaseException:
            try:
                self._close_job()
            finally:
                checked(close(self.event))
            raise

    def _close_job(self):
        if self.job is not None:
            checked(close(self.job))
            self.job = None

    def _observe_parent(self):
        if self.parent_exit is not None:
            return
        exit_code = self.original_exit()
        if exit_code is None:
            return
        self.parent_exit = exit_code
        if exit_code != 0 or active_job_count(self.job) != 0:
            raise RuntimeError("R4_ORIGINAL_PARENT_EXIT_REVOKES_JOB")
        # A normal empty job can be closed promptly. RELEASE still needs the
        # original parent's formal proof, exact archive and unchanged lease.
        self._close_job()

    def _remaining(self):
        if self.expired is None:
            try:
                self._observe_parent()
                return self.observer.remaining_ns()
            except BaseException as error:
                self.expired = error
        reason = "R4_JOB_EXECUTION_BUDGET_EXPIRED_KEEP_RESERVATION"
        if isinstance(self.expired,RuntimeError) and str(self.expired)=="R4_ORIGINAL_PARENT_EXIT_REVOKES_JOB":
            reason = str(self.expired)
        failure = RuntimeError(reason)
        for cleanup in (self._signal_revocation,self._close_job):
            try:
                cleanup()
            except BaseException as error:
                failure.add_note(repr(error))
        raise failure from self.expired

    def _signal_revocation(self):
        if not self.signalled:
            signal(self.event)
            self.signalled = True

    def _watch(self):
        while not self.stop.is_set():
            try:
                with self.lock:
                    remaining = self._remaining()
            except RuntimeError:
                return
            self.stop.wait(min(remaining / 1000000000, 0.1))

    def transfer(self, api, parent, identity):
        with self.lock:
            self._remaining()
            if api.process_identity(parent) != identity or not api.alive(parent):
                raise RuntimeError("R4_JOB_EXECUTION_ORIGINAL_PARENT")
            handle = api.duplicate_into(self.job, parent, 5)
            waiting=api.duplicate_into(self.event,parent,0x100000)
            return dict(protocol="DSG_PI_TEMPORARY_JOB_HANDLE_V2", handle=str(handle),
                        revocation=str(waiting),budget=self.anchor.packet())

    def require_running(self):
        with self.lock:
            self._remaining()

    def close(self):
        self.stop.set()
        try:
            self.thread.join(timeout=3)
            if self.thread.is_alive():
                raise RuntimeError("R4_JOB_EXECUTION_WATCHER_UNCERTAIN")
        finally:
            with self.lock:
                try:
                    self._close_job()
                finally:
                    checked(close(self.event))

import hashlib
import re

MARKER = "DSG_R4_JOB_BUDGET_V1"
LIMIT = 1048576


def read_reviewed_seconds(raw, *, expected_sha256, expected_bytes):
    if (type(raw) is not bytes or type(expected_bytes) is not int or
            not 0 < expected_bytes <= LIMIT or len(raw) != expected_bytes or
            type(expected_sha256) is not str or re.fullmatch("[a-f0-9]{64}",expected_sha256) is None or
            hashlib.sha256(raw).hexdigest() != expected_sha256):
        raise ValueError("REVIEWED_PLAN_PIN")
    try:
        text = raw.decode("utf-8","strict").replace("\r\n","\n")
    except UnicodeDecodeError as error:
        raise ValueError("REVIEWED_PLAN_TEXT") from error
    if text.startswith("\ufeff") or re.search(r"[\x00-\x08\x0b-\x1f\x7f\u0085\u2028\u2029]",text):
        raise ValueError("REVIEWED_PLAN_TEXT")
    rows = [line for line in text.split("\n") if MARKER in line]
    if len(rows) != 1:
        raise ValueError("REVIEWED_PLAN_BUDGET_ROSTER")
    value = re.fullmatch(MARKER + r" seconds=([1-9][0-9]{0,3})",rows[0])
    if value is None or not 1 <= int(value[1]) <= 3600:
        raise ValueError("REVIEWED_PLAN_BUDGET_VALUE")
    return int(value[1])

def read_bound_seconds(pin, *, project_root):
    root=Path(project_root)
    path=root/"OPERATION-PLAN.txt"
    if (not root.is_absolute() or type(pin) is not dict or set(pin)!={"path","sha256","byteLength"} or
            Path(pin["path"])!=path or type(pin["byteLength"]) is not int or
            not 0<pin["byteLength"]<=65536):
        raise ValueError("REVIEWED_PLAN_DESCRIPTOR")
    files=WindowsFiles()
    with ExitStack() as stack:
        for directory in (*reversed(root.parents), root):
            stack.enter_context(files.directory(directory))
        handle,stream=stack.enter_context(files.reader(path))
        basic=files.info(handle,0,BasicInfo)
        standard=files.info(handle,1,StandardInfo)
        if (basic.attributes&0x410 or standard.directory or standard.links!=1 or
                standard.delete_pending or standard.size!=pin["byteLength"]):
            raise ValueError("REVIEWED_PLAN_FILE_SHAPE")
        raw=stream.read(pin["byteLength"]+1)
        return read_reviewed_seconds(raw,expected_sha256=pin["sha256"],expected_bytes=pin["byteLength"])

JOB_PLAN_SHA256 = "315a9ad41e61088e9f4070115131019bba5cdb27b341eff51474f40bdc0664f1"
JOB_PLAN_BYTES = 13013
JOB_PLAN_TREE = "O:/dsg-shared-runtime-v3/calibration-api-probe-integration-20261117-r1/"


def job_factory_from_reviewed_plan(argv):
    path,digest,length=argv
    if (re.fullmatch(re.escape(JOB_PLAN_TREE)+r"[a-z0-9][a-z0-9-]{0,89}/project/OPERATION-PLAN\.txt",path) is None or
            digest!=JOB_PLAN_SHA256 or length!=str(JOB_PLAN_BYTES)):
        raise ValueError("GUARDIAN_JOB_REVIEWED_PLAN_REQUIRED")
    pin=dict(path=path,sha256=digest,byteLength=JOB_PLAN_BYTES)
    seconds=read_bound_seconds(pin,project_root=Path(path).parent)
    def create(**scope):
        return GuardianExecution(**scope,seconds=seconds)
    return create


OBSERVER_RESERVATION = re.compile(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}")
OBSERVER_OPERATION = re.compile(r"[a-f0-9]{32}")


def unique_object(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("RECONCILE_DUPLICATE_KEY")
        result[key] = value
    return result


def close_lock(files, handle):
    if not files.close_handle(handle):
        raise RuntimeError("RECONCILE_LOCK_CLOSE")


def classify_archive_release(state, archive, archive_id, operation, reservation, *, state_ids, lock_id):
    if (type(operation) is not str or OBSERVER_OPERATION.fullmatch(operation) is None or
            type(reservation) is not str or OBSERVER_RESERVATION.fullmatch(reservation) is None):
        raise ValueError("RECONCILE_SCOPE_FORMAT")
    state, archive = Path(state), Path(archive)
    if not state.is_absolute() or not archive.is_absolute():
        raise ValueError("RECONCILE_ABSOLUTE_ROOTS")
    files = WindowsFiles()
    target = archive / ("api-probe-" + operation)
    try:
        with ExitStack() as held:
            directories=(*reversed(state.parents),state)
            if type(state_ids) is not tuple or len(state_ids)!=len(directories):
                return "PRESERVE_UNCERTAIN"
            for directory, expected in zip(directories,state_ids,strict=True):
                handle=held.enter_context(files.directory(directory))
                if files.identity(handle)!=expected:
                    return "PRESERVE_UNCERTAIN"
            lock = files.open(state / "host.lock", 0x80000000, 0, 0)
            held.callback(close_lock, files, lock)
            if files.identity(lock)!=lock_id:
                return "PRESERVE_UNCERTAIN"
            basic = files.info(lock, 0, BasicInfo)
            standard = files.info(lock, 1, StandardInfo)
            if basic.attributes & 0x410 or standard.links != 1 or standard.delete_pending:
                return "PRESERVE_UNCERTAIN"
            for directory in (*reversed(archive.parents), archive):
                handle = held.enter_context(files.directory(directory))
            check_archive_root(files, handle, archive_id)

            def record(leaf, optional=False):
                try:
                    handle, stream = held.enter_context(files.reader(state / leaf))
                except OSError as error:
                    if optional and error.winerror == 2:
                        return None,None
                    raise
                meta, raw = files.snapshot(handle, stream)
                value = json.loads(raw, object_pairs_hook=unique_object)
                if type(value) is not dict:
                    raise ValueError("RECONCILE_RECORD_SHAPE")
                return value,release_record_pin(meta,raw)

            active,_ = record("active.json", optional=True)
            if active is not None:
                active_id = active.get("reservation")
                if (active.get("protocol") != "DSG_PI_SERIAL_V1" or type(active_id) is not str or
                        OBSERVER_RESERVATION.fullmatch(active_id) is None):
                    return "PRESERVE_UNCERTAIN"
                if active_id == reservation:
                    return "PRESERVE_ACTIVE"
            receipt,_ = record(reservation + "-released.json", optional=True)
            if receipt is None:
                try:
                    held.enter_context(files.directory(target))
                except OSError as error:
                    if error.winerror in {2,3}:
                        return "PRESERVE_ARCHIVE_ABSENT"
                    raise
                try:
                    held.enter_context(files.reader(target / ARCHIVE_COMMIT))
                except OSError as error:
                    if error.winerror == 2:
                        return "PRESERVE_UNCOMMITTED"
                    raise
                return "PRESERVE_MARKER_WITHOUT_RECEIPT"
            acquired_name=reservation+"-acquired.json"
            original_name=reservation+"-original.json"
            acquired,acquired_pin=record(acquired_name)
            original,original_pin=record(original_name)
            expected_proof=dict(state=[identity_record(value) for value in state_ids],
                               lock=identity_record(lock_id),
                               records={acquired_name:acquired_pin,original_name:original_pin})
            if receipt.get("stateProof")!=expected_proof:
                return "PRESERVE_UNCERTAIN"
            binding = dict(protocol="DSG_PI_SERIAL_V1", milestone="BKL-051", operation=operation,
                           reservation=reservation)
            if (any(acquired.get(key) != value or receipt.get(key) != value for key, value in binding.items())
                    or any(receipt.get(key) != value for key, value in acquired.items())
                    or type(receipt.get("parentExitCode")) is not int or receipt["parentExitCode"] != 0
                    or set(original) != {"pid", "callerPid", "creationFiletime"}
                    or any(type(original[key]) is not int or original[key] <= 0 for key in original)):
                return "PRESERVE_UNCERTAIN"
            with archive_release_custody(archive, archive_id, receipt.get("archiveProof"), operation, reservation):
                return "VERIFIED_RELEASE"
    except (OSError, RuntimeError, ValueError):
        return "PRESERVE_UNCERTAIN"



def identity_from_pin(value):
    if (type(value) is not list or len(value)!=2 or type(value[0]) is not str
            or re.fullmatch(r"[1-9][0-9]{0,19}",value[0]) is None or int(value[0])>=2**64
            or type(value[1]) is not str or re.fullmatch(r"[0-9a-f]{32}", value[1]) is None
            or value[1]=="0"*32):
        raise ValueError("ARCHIVE_OBSERVER_BAD_IDENTITY_PIN")
    return int(value[0]),bytes.fromhex(value[1])


def observations_from_current(expected_sha, operation, reservation, *, common_root, archive_root, guardian_path):
    from hashlib import sha256
    if type(expected_sha) is not str or re.fullmatch(r"[0-9a-f]{64}",expected_sha) is None:
        raise ValueError("ARCHIVE_OBSERVER_CURRENT_PIN")
    files=WindowsFiles()
    with ExitStack() as held:
        for directory in (*reversed(common_root.parents),common_root):
            held.enter_context(files.directory(directory))
        handle,stream=held.enter_context(files.reader(common_root/"CURRENT.json"))
        _,raw=files.snapshot(handle,stream)
        if sha256(raw).hexdigest()!=expected_sha:
            raise ValueError("ARCHIVE_OBSERVER_CURRENT_CHANGED")
        current=json.loads(raw,object_pairs_hook=unique_object)
        if (type(current) is not dict or current.get("protocol")!="DSG_PI_COMMON_COORDINATION_R4"
                or current.get("state")!="COMMON_POLICY_REQUIRES_QUALIFIED_BINDINGS"
                or current.get("identityProtocol")!="DSG_PARENT_IDENTITY_FD3_V2"
                or current.get("root")!=str(common_root) or current.get("sharedState")!=str(common_root/STATE.name)
                or current.get("newScientificPlanBindingRequired") is not True
                or current.get("recoveryOrAutomaticRetryProvided") is not False):
            raise ValueError("ARCHIVE_OBSERVER_CURRENT_SCOPE")
        guard_pin=current.get("reviewedGuardianSha256")
        if type(guard_pin) is not str or re.fullmatch(r"[0-9a-f]{64}",guard_pin) is None:
            raise ValueError("ARCHIVE_OBSERVER_GUARDIAN_PIN")
        guardian,stream=held.enter_context(files.reader(guardian_path))
        stat=files.info(guardian,1,StandardInfo)
        attr=files.info(guardian,0,BasicInfo)
        exact=stream.read(1048577)
        if (stat.links!=1 or stat.delete_pending or stat.directory or attr.attributes&0x410 or
                stat.size!=len(exact) or not 0<len(exact)<=1048576 or sha256(exact).hexdigest()!=guard_pin):
            raise ValueError("ARCHIVE_OBSERVER_GUARDIAN_CHANGED")
        observer=current.get("archiveObserver")
        if (type(observer) is not dict or set(observer)!={"protocol","stateIds","lockId","archiveId"}
                or observer["protocol"]!="DSG_R4_ARCHIVE_OBSERVER_V1" or type(observer["stateIds"]) is not list):
            raise ValueError("ARCHIVE_OBSERVER_POLICY_REQUIRED")
        state_ids=tuple(identity_from_pin(value) for value in observer["stateIds"])
        lock_id=identity_from_pin(observer["lockId"])
        archive_id=identity_from_pin(observer["archiveId"])
        state=common_root/STATE.name
        if len(state_ids)!=len(state.parts):
            raise ValueError("ARCHIVE_OBSERVER_STATE_ROSTER")
        return classify_archive_release(state,archive_root,archive_id,operation,reservation,
                                        state_ids=state_ids,lock_id=lock_id)


def observe_main(argv):
    if len(argv)!=3:
        raise ValueError("ARCHIVE_OBSERVER_EXACT_ARGUMENTS_REQUIRED")
    sha,operation,reservation=argv
    state=observations_from_current(sha,operation,reservation,common_root=ROOT,
                                    archive_root=ARCHIVE_ROOT,guardian_path=ROOT/"coordinator.py")
    print(json.dumps(dict(protocol="DSG_R4_ARCHIVE_OBSERVATION_V1", operation=operation,
                          reservation=reservation, status=state)),flush=True)


REGISTRY_MODULES = {
    "registry_binding.py": "3e127a5080b4f16d9cde759a065c39f1d3a5502b39511194ae5ea123b4b7379e",
    "identita.py": "8829dfbb2934b5d4c10d31267fd4e3e74b858d1c4a763ae57f8eed46727ffe4b",
}


def pinned_registry_module(leaf):
    path = Path(__file__).parent / leaf
    with path.open("rb") as stream:
        raw = stream.read(65537)
    if not 0 < len(raw) <= 65536 or hashlib.sha256(raw).hexdigest() != REGISTRY_MODULES[leaf]:
        raise ValueError("R4_REGISTRY_MODULE_PIN")
    namespace = {"__file__": str(path), "__name__": "r4_" + leaf.removesuffix(".py")}
    exec(compile(raw, str(path), "exec", dont_inherit=True), namespace)
    return namespace


def installed_registry_scope(current_sha256):
    policy = pinned_registry_module("registry_binding.py")
    identity = pinned_registry_module("identita.py")
    return policy["local_machine_binding"](current_sha256, globals(), identity["bound_state"])


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--milestone', choices=MILESTONES, required=True)
    parser.add_argument('--operation', required=True)
    parser.add_argument('--guardian', action='store_true')
    parser.add_argument('--identity-v2', action='store_true')
    parser.add_argument('--registry-current-sha256', required=True)
    parser.add_argument('--launch-custody-v1', action='store_true')
    parser.add_argument('--archive-root-id-v1')
    parser.add_argument('--job-plan-v1',nargs=3)
    parser.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ['--'] else args.command
    if not args.guardian or not args.identity_v2:
        raise ValueError('REVIEWED_IDENTITY_GUARDIAN_REQUIRED_BEFORE_LEASE')
    if args.guardian:
        if re.fullmatch(r"[a-f0-9]{64}", args.registry_current_sha256) is None:
            raise ValueError("R4_REGISTRY_BINDING_CURRENT")
        registry_scope = installed_registry_scope(args.registry_current_sha256)
        if command:
            raise ValueError('GUARDIAN_HAS_NO_CHILD_COMMAND')
        if args.job_plan_v1 is not None and args.archive_root_id_v1 is None:
            raise ValueError("GUARDIAN_JOB_REQUIRES_SCOPED_ARCHIVE")
        if args.archive_root_id_v1 is not None:
            if (not args.launch_custody_v1 or args.milestone != 'BKL-051' or
                    re.fullmatch('[a-f0-9]{32}', args.operation) is None):
                raise ValueError("GUARDIAN_ARCHIVE_MODE_SCOPE")
            archive_root_identity(args.archive_root_id_v1)
            if args.job_plan_v1 is None:
                raise ValueError("GUARDIAN_JOB_REVIEWED_PLAN_REQUIRED")
            execution_factory=job_factory_from_reviewed_plan(args.job_plan_v1)
            return serve(args.milestone, args.operation, share_launch_custody=True,
                         archive_root=ARCHIVE_ROOT, archive_pin=args.archive_root_id_v1,
                         execution_factory=execution_factory, registry_scope=registry_scope)
        return serve(args.milestone, args.operation, share_launch_custody=args.launch_custody_v1, registry_scope=registry_scope)
    return run(args.milestone, args.operation, command)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--observe-archive-v1']:
        observe_main(sys.argv[2:])
    elif sys.argv[1:] == ['--snapshot-only']:
        rows = validated(toolhelp(), wts())
        print(json.dumps([[pid,*row] for pid,row in rows.items()]))
    else:
        sys.exit(main())
