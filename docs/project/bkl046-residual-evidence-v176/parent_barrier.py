"""Original Windows parent handshake; the scientific entry must follow this barrier."""

import ctypes
from ctypes import wintypes
import json
import msvcrt
import os
import re
import time

from binding import DESCRIPTOR_SHA256, OPERATIONS, R4_MANIFEST_SHA256, RETIRED, record, require


LIMIT = 1024
PIPE_TIMEOUT_SECONDS = 55
PROTOCOL = "BKL046_DRIZZLE_CENTERING_START_BOUND_PARENT_V1"


def creation_filetime():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel.GetProcessTimes.restype = wintypes.BOOL
    values = [wintypes.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(kernel.GetCurrentProcess(), *(ctypes.byref(value) for value in values)):
        raise ctypes.WinError(ctypes.get_last_error())
    birth = (values[0].dwHighDateTime << 32) | values[0].dwLowDateTime
    require(birth > 0, "NO_ORIGINAL_PARENT_CREATION_TIME")
    return str(birth)


def read_one_frame(fd):
    msvcrt.setmode(fd, os.O_BINARY)
    handle = msvcrt.get_osfhandle(fd)
    peek = ctypes.WinDLL("kernel32", use_last_error=True).PeekNamedPipe
    peek.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
                     ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
    peek.restype = wintypes.BOOL
    available = wintypes.DWORD()
    deadline = time.monotonic() + PIPE_TIMEOUT_SECONDS
    payload = bytearray()
    while time.monotonic() < deadline:
        if not peek(handle, None, 0, None, ctypes.byref(available), None):
            error = ctypes.get_last_error()
            if error == 109:  # ERROR_BROKEN_PIPE, after reading any buffered bytes.
                break
            raise ctypes.WinError(error)
        if available.value == 0:
            time.sleep(0.01)
            continue
        require(len(payload) + available.value <= LIMIT, "PARENT_BARRIER_FRAME_OVERSIZE")
        chunk = os.read(fd, available.value)
        require(len(chunk) == available.value, "PARENT_BARRIER_SHORT_READ")
        payload.extend(chunk)
    else:
        raise ValueError("PARENT_BARRIER_DEADLINE")
    require(payload.endswith(b"\n") and payload.count(b"\n") == 1, "PARENT_BARRIER_FRAME_INVALID")
    return bytes(payload)


def wait_for_original_bound(bank):
    """Publish own FD3 identity, then accept one EOF-framed continuation from the operator."""
    birth = creation_filetime()
    pid, caller = os.getpid(), os.getppid()
    frame = f"{pid} {birth}\n".encode("ascii")
    msvcrt.setmode(3, os.O_BINARY)
    with os.fdopen(3, "wb", buffering=0) as identity_pipe:
        require(identity_pipe.write(frame) == len(frame), "PARENT_IDENTITY_SHORT_WRITE")
    value = record(read_one_frame(0), {
        "protocol", "operation", "reservation", "manifestSha256", "pid",
        "callerPid", "creationFiletime", "activeSha256", "originalSha256", "descriptorSha256"
    })
    require(value["protocol"] == PROTOCOL and value["operation"] == OPERATIONS[bank]
            and value["manifestSha256"] == R4_MANIFEST_SHA256, "PARENT_BARRIER_SCOPE_MISMATCH")
    require(value["descriptorSha256"] == DESCRIPTOR_SHA256, "PARENT_DESCRIPTOR_PIN")
    require(type(value["pid"]) is int and value["pid"] == pid
            and type(value["callerPid"]) is int and value["callerPid"] == caller
            and value["creationFiletime"] == birth, "PARENT_BARRIER_OWN_IDENTITY_MISMATCH")
    reservation = value["reservation"]
    require(type(reservation) is str and re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
        reservation
    ) is not None and reservation not in RETIRED, "PARENT_BARRIER_RESERVATION_INVALID")
    for key in ("activeSha256", "originalSha256"):
        require(type(value[key]) is str and re.fullmatch("[0-9a-f]{64}", value[key]) is not None,
                "PARENT_BARRIER_RECORD_PIN_INVALID")
    return value
