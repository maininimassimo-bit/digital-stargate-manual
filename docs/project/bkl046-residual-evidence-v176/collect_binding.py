"""Read live original-process and registry evidence for the Primary2048 barrier."""

from contextlib import ExitStack, contextmanager
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
from types import ModuleType

from binding import record, require, validate


ROOT = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
COORDINATOR_SHA256 = "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
ACTIVE_FIELDS = {"protocol", "milestone", "operation", "reservation", "coordinatorPid", "startedUTC"}
FILE_FIELDS = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns",
               "st_birthtime_ns", "st_nlink", "st_file_attributes")


def signature(info):
    return tuple(getattr(info, name) for name in FILE_FIELDS)


def read_stable(path, limit=4096):
    for component in (*reversed(path.parents), path):
        require(not component.lstat().st_file_attributes & 0x400, "REPARSE_PATH_REFUSED")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and 0 < before.st_size <= limit, "WRONG_FILE_TYPE_OR_SIZE")
    with path.open("rb", buffering=0) as stream:
        require(signature(os.fstat(stream.fileno())) == signature(before), "FILE_CHANGED_AT_OPEN")
        raw = stream.read(limit + 1)
        require(len(raw) == before.st_size, "FILE_READ_LENGTH_MISMATCH")
        require(signature(os.fstat(stream.fileno())) == signature(before), "FILE_CHANGED_WHILE_OPEN")
    require(signature(path.lstat()) == signature(before), "FILE_CHANGED_AFTER_CLOSE")
    return raw, signature(before)


def read_records(state, expected_guardian):
    active = read_stable(state / "active.json")
    value = record(active[0], ACTIVE_FIELDS)
    reservation = value["reservation"]
    require(type(reservation) is str and re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
        reservation
    ) is not None, "INVALID_RESERVATION")
    require(type(value["coordinatorPid"]) is int
            and value["coordinatorPid"] == expected_guardian, "UNOWNED_GUARDIAN")
    acquired = read_stable(state / (reservation + "-acquired.json"))
    original = read_stable(state / (reservation + "-original.json"))
    return active, acquired, original


class ProcessObservers:
    def __init__(self, toolhelp):
        self.toolhelp = toolhelp
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel.OpenProcess.restype = wintypes.HANDLE
        self.kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        self.kernel.GetProcessTimes.restype = wintypes.BOOL
        self.kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self.kernel.WaitForSingleObject.restype = wintypes.DWORD
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel.CloseHandle.restype = wintypes.BOOL

    @contextmanager
    def open(self, pid):
        handle = self.kernel.OpenProcess(0x101000, False, pid)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            yield handle
        finally:
            if not self.kernel.CloseHandle(handle):
                raise ctypes.WinError(ctypes.get_last_error())

    def sample(self, handles):
        rows = self.toolhelp()
        facts = {}
        for pid, handle in handles.items():
            require(pid in rows and self.kernel.WaitForSingleObject(handle, 0) == 258,
                    "ORIGINAL_PROCESS_NOT_LIVE")
            times = [wintypes.FILETIME() for _ in range(4)]
            if not self.kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
                raise ctypes.WinError(ctypes.get_last_error())
            creation = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
            _, parent_pid = rows[pid]
            facts[pid] = dict(pid=pid, creationFiletime=creation, parentPid=parent_pid, alive=True)
        return facts


def collect(state, bank, ack, expected_guardian, toolhelp):
    require(type(expected_guardian) is int and 0 < expected_guardian < 2**32, "INVALID_GUARDIAN_PID")
    require(type(ack) is dict and type(ack.get("pid")) is int and type(ack.get("callerPid")) is int,
            "INVALID_ACK_IDENTITY")
    caller, parent = ack["callerPid"], ack["pid"]
    require(caller == os.getppid() and 0 < parent < 2**32, "UNEXPECTED_COLLECTOR_CALLER")
    pids = (caller, expected_guardian, parent)
    require(len(set(pids)) == 3, "PROCESS_ROLES_OVERLAP")
    observers = ProcessObservers(toolhelp)
    with ExitStack() as stack:
        handles = {pid: stack.enter_context(observers.open(pid)) for pid in pids}
        before = observers.sample(handles)
        records = read_records(state, expected_guardian)
        require(records == read_records(state, expected_guardian), "GUARDIAN_RECORDS_CHANGED")
        require(before == observers.sample(handles), "PROCESS_FACTS_CHANGED")
        observed = datetime.now(timezone.utc).isoformat()
        return validate(*(item[0] for item in records), ack, bank=bank, operator=before[caller],
                        guardian=before[expected_guardian], scientific_parent=before[parent],
                        observed_at=observed)


def coordinator_module():
    path = ROOT / "coordinator.py"
    raw, _ = read_stable(path, limit=65536)
    require(sha256(raw).hexdigest() == COORDINATOR_SHA256, "INSTALLED_COORDINATOR_HASH_MISMATCH")
    module = ModuleType("pinned_read_only_coordinator")
    exec(compile(raw, str(path), "exec"), module.__dict__)
    return module


def main():
    request = record(sys.stdin.buffer.read(4097), {"ack", "bank", "guardianPid"})
    result = collect(ROOT / "state", request["bank"], request["ack"], request["guardianPid"],
                     coordinator_module().toolhelp)
    print(json.dumps(result, separators=(",", ":")))


if __name__ == "__main__":
    main()
