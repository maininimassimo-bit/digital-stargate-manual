"""Read the outcome of an already-bound R4 reservation without retrying it."""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
from uuid import UUID

ROOT = Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
CURRENT_SHA = "da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd"
ACQUIRED = {"protocol", "milestone", "operation", "reservation", "coordinatorPid", "startedUTC"}
ORIGINAL = {"pid", "creationFiletime", "callerPid"}

def require(condition, label):
    if not condition:
        raise ValueError(label)

def regular(path, directory=False):
    info = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    require(kind(info.st_mode) and not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "UNEXPECTED_R4_PATH_TYPE")

def read(path, optional=False):
    try:
        regular(path)
        with path.open("rb") as stream:
            raw = stream.read(4097)
    except FileNotFoundError:
        if optional:
            return None
        raise
    require(0 < len(raw) <= 4096, "UNEXPECTED_R4_RECORD_SIZE")
    return raw

def strict_object(raw):
    def pairs(items):
        values = dict(items)
        require(len(values) == len(items), "DUPLICATE_R4_FIELD")
        return values

    def reject_constant(_):
        raise ValueError("INVALID_R4_NUMBER")

    row = json.loads(raw, object_pairs_hook=pairs, parse_constant=reject_constant)
    require(type(row) is dict, "INVALID_R4_RECORD")
    return row

def utc(value):
    stamp = datetime.fromisoformat(value)
    require(stamp.utcoffset() == timedelta(0), "NON_UTC_R4_TIMESTAMP")
    return stamp

@contextmanager
def locked_state(state):
    regular(state, directory=True)
    file = state / "host.lock"
    regular(file)
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                             ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    k.CreateFileW.restype = wintypes.HANDLE
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.CloseHandle.restype = wintypes.BOOL
    handle = k.CreateFileW(str(file), 0x80000000, 0, None, 3, 0x80, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        yield
    finally:
        if not k.CloseHandle(handle):
            raise ctypes.WinError(ctypes.get_last_error())

def acquired_shape(row):
    require(set(row) == ACQUIRED and row["protocol"] == "DSG_PI_SERIAL_V1"
            and row["milestone"] in ("BKL-046", "BKL-049", "BKL-051")
            and isinstance(row["operation"], str) and 0 < len(row["operation"]) <= 160
            and isinstance(row["reservation"], str) and str(UUID(row["reservation"])) == row["reservation"]
            and type(row["coordinatorPid"]) is int and row["coordinatorPid"] > 0,
            "INVALID_R4_ACQUISITION")
    return utc(row["startedUTC"])

def classify(state, scope):
    """Call only while holding state/host.lock. Return exact bytes for archiving."""
    operation, reservation = scope["operation"], scope["reservation"]
    require(re.fullmatch(r"[a-f0-9]{32}",operation) is not None
            and str(UUID(reservation)) == reservation, "INVALID_BOUND_SCOPE")
    records = {name: read(state / f"{reservation}-{name}.json", optional=name == "released")
               for name in ("acquired", "original", "released")}
    records["active"] = read(state / "active.json", optional=True)
    pins = {name: sha256(value).hexdigest() for name, value in records.items() if value is not None}
    require(pins["acquired"] == scope["activeSha256"] and pins["original"] == scope["originalSha256"],
            "ISSUED_SCOPE_DIGEST_MISMATCH")
    acquired, original = (strict_object(records[name]) for name in ("acquired", "original"))
    started = acquired_shape(acquired)
    require((acquired["milestone"], acquired["operation"], acquired["reservation"]) ==
            ("BKL-046", operation, reservation), "R4_ACQUISITION_SCOPE_MISMATCH")
    require(set(original) == ORIGINAL and all(type(value) is int and value > 0 for value in original.values())
            and original["pid"] == scope["pid"]
            and str(original["creationFiletime"]) == scope["creationFiletime"]
            and original["callerPid"] == scope["callerPid"], "R4_ORIGINAL_SCOPE_MISMATCH")
    active = strict_object(records["active"]) if records["active"] is not None else None
    own_active = False
    if active is not None:
        acquired_shape(active)
        own_active = active["reservation"] == reservation
        if own_active:
            require(records["active"] == records["acquired"], "ACTIVE_ACQUISITION_DISAGREES")
    if records["released"] is None:
        status = "RETAINED" if own_active else "OUTCOME_UNCONFIRMED"
    else:
        released = strict_object(records["released"])
        require(set(released) == ACQUIRED | {"parentExitCode", "releasedUTC"}
                and {key: released[key] for key in ACQUIRED} == acquired
                and type(released["coordinatorPid"]) is int
                and type(released["parentExitCode"]) is int and released["parentExitCode"] == 0
                and utc(released["releasedUTC"]) >= started, "INVALID_R4_RELEASE")
        status = "PARTIAL_RELEASE_ACTIVE_REMAINS" if own_active else "RELEASE_CONFIRMED"
    return {"operation": operation, "reservation": reservation, "status": status,
            "sha256": pins, "otherReservationActive": active is not None and not own_active}, records

def read_canonical(scope):
    """Read only, under the existing production lock; never create or change state."""
    state = ROOT / "state"
    with locked_state(state):
        require(sha256(read(ROOT / "CURRENT.json")).hexdigest() == CURRENT_SHA,
                "INSTALLED_R4_CURRENT_CHANGED")
        return classify(state, scope)
