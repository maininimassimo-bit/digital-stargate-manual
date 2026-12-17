"""Host-wide admission wrapper. Never starts/closes PixInsight itself."""
from contextlib import ExitStack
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
    def __init__(self, milestone, operation, state=STATE, scanner=scan_pixinsight):
        if milestone not in MILESTONES or not operation or len(operation) > 160:
            raise ValueError('INVALID_OWNER')
        self.state, self.scanner = Path(state), scanner
        self.record = dict(protocol='DSG_PI_SERIAL_V1', milestone=milestone, operation=operation,
                           reservation=str(uuid.uuid4()), coordinatorPid=os.getpid(),
                           startedUTC=datetime.now(timezone.utc).isoformat())
        self.handle = None
        self.claimed = False
        self.registry = ExitStack()

    def acquire(self, *, before_claim=None, registry_scope=None):
        required = guarded_release_required(self.record['operation'])
        if required and before_claim is None:
            raise RuntimeError('F06_GUARDED_RELEASE_REQUIRED')
        if required and registry_scope is None:
            raise RuntimeError('F06_REGISTRY_BINDING_REQUIRED')
        if (before_claim is not None or registry_scope is not None) and (
            self.record['operation'] != F06_OPERATION or self.record['milestone'] != 'BKL-051'
        ):
            raise RuntimeError('F06_GUARDED_RELEASE_SCOPE')
        if self.handle is not None:
            raise RuntimeError('ALREADY_ACQUIRED')
        if registry_scope is None:
            self.state.mkdir(parents=True, exist_ok=True)
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        kernel.CreateFileW.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.CloseHandle.restype = wintypes.BOOL
        self.kernel = kernel
        try:
            if registry_scope is None:
                verify_lock = None
                disposition, flags = 4, 0x80  # OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL
            else:
                verify_lock = self.registry.enter_context(registry_scope(self.state))
                disposition, flags = 3, 0x00200000  # OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT
            handle = kernel.CreateFileW(
                str(self.state / 'host.lock'), 0xC0000000, 0, None, disposition, flags, None
            )
            if handle == ctypes.c_void_p(-1).value:
                raise OSError(ctypes.get_last_error(), 'HOST_BUSY_OR_LOCK_UNAVAILABLE')
            self.handle = handle
            if verify_lock is not None:
                verify_lock(handle)
            if (self.state / 'active.json').exists():
                raise RuntimeError('UNRESOLVED_PREVIOUS_RESERVATION_NO_AUTOMATIC_RECOVERY')
            if self.scanner():
                raise RuntimeError('PIXINSIGHT_ALREADY_PRESENT_NO_ADOPTION')
            if before_claim is not None:
                before_claim()
            write_new(self.state / 'active.json', self.record)
            self.claimed = True
            write_new(self.state / (self.record['reservation'] + '-acquired.json'), self.record)
        except BaseException:
            self.close_handle()
            raise
        return self

    def release_after_exit(self, returncode, *, before_commit=None):
        if guarded_release_required(self.record['operation']) and before_commit is None:
            raise RuntimeError('F06_GUARDED_RELEASE_REQUIRED')
        if self.handle is None or not self.claimed or type(returncode) is not int:
            raise RuntimeError('NO_OWNED_COMPLETED_PARENT')
        if returncode != 0:
            raise RuntimeError('PARENT_FAILED_RESERVATION_RETAINED')
        if self.scanner():
            raise RuntimeError('PIXINSIGHT_STILL_PRESENT_RESERVATION_RETAINED')
        current = json.loads((self.state / 'active.json').read_text(encoding='utf-8'))
        if current != self.record:
            raise RuntimeError('RESERVATION_CHANGED')
        if before_commit is not None:
            before_commit()
        write_new(self.state / (self.record['reservation'] + '-released.json'),
                  dict(self.record, parentExitCode=returncode, releasedUTC=datetime.now(timezone.utc).isoformat()))
        (self.state / 'active.json').unlink()
        self.claimed = False
        self.close_handle()

    def close_handle(self):
        try:
            if self.handle is not None:
                self.kernel.CloseHandle(self.handle)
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


def serve(milestone, operation, state=STATE, scanner=scan_pixinsight):
    # Separate guardian: does not wrap/replace the original child's transport.
    with original_caller() as live_pid:
        return serve_bound(milestone, operation, state, scanner, live_pid)

def serve_bound(milestone, operation, state, scanner, live_pid, *, guarded=None):
    lease = Lease(milestone, operation, state, scanner).acquire(
        before_claim=guarded.preflight if guarded is not None else None,
        registry_scope=guarded.registry_scope if guarded is not None else None,
    )
    original = None
    try:
        now = wintypes.FILETIME()
        ctypes.WinDLL('kernel32').GetSystemTimeAsFileTime(ctypes.byref(now))
        earliest = (now.dwHighDateTime << 32) | now.dwLowDateTime
        ready = dict(status='LEASE_READY', reservation=lease.record['reservation'])
        if guarded is not None:
            ready['releaseProtocol'] = guarded.protocol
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
        write_new(lease.state / (lease.record['reservation'] + '-original.json'), original.identity)
        if guarded is not None:
            guarded.on_bind(lease, original)
        print(json.dumps(dict(original.identity,status='ORIGINAL_BOUND',creationFiletime=str(original.identity['creationFiletime']))), flush=True)
        if guarded is not None:
            raw = sys.stdin.buffer.readline(guarded.max_command+1)
            print(json.dumps(guarded(raw, lease, original, live_pid)), flush=True)
            return 0
        if receive('RELEASE') != {'command': 'RELEASE'}:
            raise RuntimeError('GUARDIAN_RELEASE_FIELDS')
        live_pid()
        lease.release_after_exit(original.exit_code())
        print(json.dumps(dict(status='LEASE_RELEASED')), flush=True)
        return 0
    finally:
        if original is not None:
            original.close()
        lease.close_handle()


if __name__ == '__main__':
    raise SystemExit('R4_F06_INTERNAL_WIRE_ONLY')
