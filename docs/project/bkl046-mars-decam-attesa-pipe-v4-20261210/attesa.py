"""Wait for a local permit pipe before sending a single request."""

import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
from pathlib import Path
from time import monotonic, sleep


ROOT = Path(__file__).resolve().parent
PIPE = ROOT.parent / "BKL046-MARS-DECam-Ordine-Avvio-SCM-20261210/broker_mandati.py"
PIPE_SHA = "be093b4d00cff949f26281183e6e6bc0697c63b1cf5e64e712bd5e25b717bf98"
source = PIPE.read_bytes()
if sha256(source).hexdigest() != PIPE_SHA:
    raise ValueError("DECAM_PIPE_READY_DEPENDENCY")
io = {"__name__": "pinned_pipe", "__file__": str(PIPE)}
exec(compile(source, str(PIPE), "exec"), io)
wait_named_pipe = io["kernel"].WaitNamedPipeW
wait_named_pipe.argtypes = [w.LPCWSTR, w.DWORD]
wait_named_pipe.restype = w.BOOL
FILE_NOT_FOUND, SEM_TIMEOUT, PIPE_BUSY = 2, 121, 231


def connect(name, cutoff, recheck):
    """Only retries opening an unavailable pipe, before writing any bytes."""
    while True:
        recheck()
        remaining = cutoff - monotonic()
        if remaining <= 0:
            raise TimeoutError("DECAM_PIPE_READY_DEADLINE")
        # Same read/write, overlapped and identification rights as the frozen client.
        handle = io["kernel"].CreateFileW(name, 0x100083, 0, None, 3, 0x40110000, None)
        if handle != io["INVALID_HANDLE"]:
            return handle
        error = ct.get_last_error()
        if error not in (FILE_NOT_FOUND, PIPE_BUSY):
            raise ct.WinError(error)
        if wait_named_pipe(name, max(1, min(50, round(remaining * 1000)))):
            continue
        error = ct.get_last_error()
        if error not in (FILE_NOT_FOUND, SEM_TIMEOUT, PIPE_BUSY):
            raise ct.WinError(error)
        if error == FILE_NOT_FOUND:
            sleep(max(0, min(0.02, cutoff - monotonic())))


def exchange(name, request, *, expected_server, verify_reply, recheck, fixture=False,
             readiness_seconds=2.0, total_seconds=8.0):
    io["check_name"](name, fixture)
    if not (0 < readiness_seconds <= 2 and readiness_seconds < total_seconds <= 8):
        raise ValueError("DECAM_PIPE_READY_BOUNDS")
    started = monotonic()
    deadline = started + total_seconds
    handle = connect(name, started + readiness_seconds, recheck)
    try:
        recheck()
        io["assert_peer"](handle, False, expected_server)
        io["write"](handle, request, deadline)
        packet = io["read"](handle, deadline)
        io["assert_peer"](handle, False, expected_server)
        if verify_reply(packet) is not True:
            raise ValueError("PJSR_BROKER_PIPE_REPLY_UNVERIFIED")
        recheck()
        io["assert_peer"](handle, False, expected_server)
        io["write"](handle, sha256(packet).hexdigest().encode("ascii"), deadline)
        return True
    finally:
        io["win"].CloseHandle(handle)
