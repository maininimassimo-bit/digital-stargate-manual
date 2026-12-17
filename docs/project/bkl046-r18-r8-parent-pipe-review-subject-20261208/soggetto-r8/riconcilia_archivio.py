"""Classify a previous R4 archive under the existing lock. No state mutation."""
from contextlib import ExitStack
from pathlib import Path
import json
import re

from . import coordinator as r4

RESERVATION = re.compile(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}")
OPERATION = re.compile(r"[a-f0-9]{32}")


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


def classify(state, archive, archive_id, operation, reservation):
    if (type(operation) is not str or OPERATION.fullmatch(operation) is None or
            type(reservation) is not str or RESERVATION.fullmatch(reservation) is None):
        raise ValueError("RECONCILE_SCOPE_FORMAT")
    state, archive = Path(state), Path(archive)
    if not state.is_absolute() or not archive.is_absolute():
        raise ValueError("RECONCILE_ABSOLUTE_ROOTS")
    files = r4.WindowsFiles()
    target = archive / ("api-probe-" + operation)
    try:
        with ExitStack() as held:
            for directory in (*reversed(state.parents), state):
                held.enter_context(files.directory(directory))
            lock = files.open(state / "host.lock", 0x80000000, 0, 0)
            held.callback(close_lock, files, lock)
            basic = files.info(lock, 0, r4.BasicInfo)
            standard = files.info(lock, 1, r4.StandardInfo)
            if basic.attributes & 0x410 or standard.links != 1 or standard.delete_pending:
                return "PRESERVE_UNCERTAIN"
            for directory in (*reversed(archive.parents), archive):
                handle = held.enter_context(files.directory(directory))
            r4.check_archive_root(files, handle, archive_id)

            def record(leaf, optional=False):
                try:
                    handle, stream = held.enter_context(files.reader(state / leaf))
                except OSError as error:
                    if optional and error.winerror == 2:
                        return None
                    raise
                _, raw = files.snapshot(handle, stream)
                value = json.loads(raw, object_pairs_hook=unique_object)
                if type(value) is not dict:
                    raise ValueError("RECONCILE_RECORD_SHAPE")
                return value

            active = record("active.json", optional=True)
            if active is not None:
                active_id = active.get("reservation")
                if (active.get("protocol") != "DSG_PI_SERIAL_V1" or type(active_id) is not str or
                        RESERVATION.fullmatch(active_id) is None):
                    return "PRESERVE_UNCERTAIN"
                if active_id == reservation:
                    return "PRESERVE_ACTIVE"
            receipt = record(reservation + "-released.json", optional=True)
            if receipt is None:
                try:
                    held.enter_context(files.directory(target))
                except OSError as error:
                    if error.winerror in {2,3}:
                        return "PRESERVE_ARCHIVE_ABSENT"
                    raise
                try:
                    held.enter_context(files.reader(target / r4.ARCHIVE_COMMIT))
                except OSError as error:
                    if error.winerror == 2:
                        return "PRESERVE_UNCOMMITTED"
                    raise
                return "PRESERVE_MARKER_WITHOUT_RECEIPT"
            acquired = record(reservation + "-acquired.json")
            original = record(reservation + "-original.json")
            binding = dict(protocol="DSG_PI_SERIAL_V1", milestone="BKL-051", operation=operation,
                           reservation=reservation)
            if (any(acquired.get(key) != value or receipt.get(key) != value for key, value in binding.items())
                    or any(receipt.get(key) != value for key, value in acquired.items())
                    or type(receipt.get("parentExitCode")) is not int or receipt["parentExitCode"] != 0
                    or set(original) != {"pid", "callerPid", "creationFiletime"}
                    or any(type(original[key]) is not int or original[key] <= 0 for key in original)):
                return "PRESERVE_UNCERTAIN"
            with r4.archive_release_custody(archive, archive_id, receipt.get("archiveProof"), operation, reservation):
                return "VERIFIED_RELEASE"
    except (OSError, RuntimeError, ValueError):
        return "PRESERVE_UNCERTAIN"

