"""Produce a terminal bootstrap receipt and qualify it against an independent SCM observation."""
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from socket import gethostname
from uuid import uuid4


SID = "S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139"
SERVICE = "DSGMarsPjsrIssuer"
HOST = "DSG-SHARED"
NAME = "bootstrap-completed.json"
HEX = re.compile(r"[a-f0-9]{64}")
ATTEMPT = re.compile(r"[a-f0-9]{32}")
kernel = ct.WinDLL("kernel32", use_last_error=True)
kernel.GetCurrentProcess.argtypes = []
kernel.GetCurrentProcess.restype = w.HANDLE
kernel.ProcessIdToSessionId.argtypes = [w.DWORD, ct.POINTER(w.DWORD)]
kernel.ProcessIdToSessionId.restype = w.BOOL
move = kernel.MoveFileExW
move.argtypes, move.restype = [w.LPCWSTR, w.LPCWSTR, w.DWORD], w.BOOL


class TelemetryHeader(ct.Structure):
    _fields_ = [("HeaderSize", w.DWORD), ("ProcessId", w.DWORD), ("ProcessStartKey", ct.c_uint64),
                ("CreateTime", ct.c_uint64), ("CreateInterruptTime", ct.c_uint64),
                ("CreateUnbiasedInterruptTime", ct.c_uint64), ("ProcessSequenceNumber", ct.c_uint64),
                ("SessionCreateTime", ct.c_uint64), ("SessionId", w.DWORD), ("BootId", w.DWORD)]


def need(value, reason):
    if not value:
        raise ValueError(reason)


def current_process():
    need(gethostname().upper() == HOST, "PJSR_RECEIPT_HOST")
    ntdll = ct.WinDLL("ntdll")
    query = ntdll.NtQueryInformationProcess
    query.argtypes = [w.HANDLE, w.DWORD, ct.c_void_p, w.DWORD, ct.POINTER(w.DWORD)]
    query.restype = ct.c_long
    buffer = ct.create_string_buffer(65536)
    actual = w.DWORD()
    rc = query(kernel.GetCurrentProcess(), 64, buffer, ct.sizeof(buffer), ct.byref(actual))
    need(rc == 0 and ct.sizeof(TelemetryHeader) <= actual.value <= len(buffer), "PJSR_RECEIPT_TELEMETRY")
    row = TelemetryHeader.from_buffer(buffer)
    session = w.DWORD()
    if not kernel.ProcessIdToSessionId(os.getpid(), ct.byref(session)):
        raise ct.WinError(ct.get_last_error())
    need(ct.sizeof(TelemetryHeader) <= row.HeaderSize <= actual.value and row.ProcessId == os.getpid()
         and row.SessionId == session.value and row.ProcessSequenceNumber > 0 and row.CreateTime > 0
         and row.BootId > 0, "PJSR_RECEIPT_TELEMETRY_SCOPE")
    return {"pid": row.ProcessId, "session": row.SessionId, "bootId": row.BootId,
            "sequence": str(row.ProcessSequenceNumber), "createdFiletime": str(row.CreateTime)}


def encode(body):
    return (json.dumps(body, separators=(",", ":"), sort_keys=True, allow_nan=False) + "\n").encode()


def create(attempt, policy_pin, process, child, provenance):
    need(ATTEMPT.fullmatch(attempt) and HEX.fullmatch(policy_pin), "PJSR_RECEIPT_INTENT")
    need(set(process) == {"pid", "session", "bootId", "sequence", "createdFiletime"}
         and type(process["session"]) is int and process["session"] == 0
         and type(process["pid"]) is int and process["pid"] > 0
         and type(process["bootId"]) is int and process["bootId"] > 0
         and all(re.fullmatch(r"[1-9][0-9]*", process[key]) for key in ("sequence", "createdFiletime")),
         "PJSR_RECEIPT_PROCESS")
    need(child["created"] is True and HEX.fullmatch(child["publicSha256"]) and HEX.fullmatch(child["bundleSha256"]),
         "PJSR_RECEIPT_BUNDLE_NOT_NEW")
    need(provenance["releaseAbsent"] is True and provenance["writeRightsDenied"] == 60
         and set(provenance["verifiedSha256"]) == {"active.json", provenance["reservation"] + "-acquired.json",
                                                     provenance["reservation"] + "-original.json"},
         "PJSR_RECEIPT_R4")
    return encode({"schema": "BKL046_MARS_PJSR_BOOTSTRAP_COMPLETED_V1", "host": HOST, "service": SERVICE,
                   "serviceSid": SID, "attempt": attempt, "workerPolicySha256": policy_pin, "process": process,
                   "bundleSha256": child["bundleSha256"], "publicSha256": child["publicSha256"],
                   "registry": provenance, "finalChecksCompleted": True})


def absent(target):
    try:
        target.lstat()
    except FileNotFoundError:
        return
    raise ValueError("PJSR_RECEIPT_OUTPUT_ALREADY_PRESENT")


def publish(folder, raw):
    target = folder / NAME
    absent(target)
    staging = folder / (".receipt-" + uuid4().hex + ".tmp")
    with staging.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    # No REPLACE_EXISTING and no cross-volume copy.
    if not move(str(staging), str(target), 8):
        error = ct.get_last_error()
        staging.unlink()
        if error in {80, 183}:
            raise ValueError("PJSR_RECEIPT_OUTPUT_ALREADY_PRESENT")
        raise ct.WinError(error)
    need(target.read_bytes() == raw, "PJSR_RECEIPT_READBACK")
    return sha256(raw).hexdigest()


def verify(raw, intent, sc_observation, bundle_pin, r4):
    need(0 < len(raw) <= 8192, "PJSR_RECEIPT_SIZE")
    body = json.loads(raw)
    need(encode(body) == raw and body["schema"] == "BKL046_MARS_PJSR_BOOTSTRAP_COMPLETED_V1"
         and body["host"] == HOST and body["service"] == SERVICE and body["serviceSid"] == SID
         and body["finalChecksCompleted"] is True, "PJSR_RECEIPT_RECORD")
    need(body["attempt"] == intent["attempt"] and body["workerPolicySha256"] == intent["workerPolicySha256"]
         and body["process"]["bootId"] == intent["bootId"], "PJSR_RECEIPT_STALE_ATTEMPT")
    need(sc_observation["service"] == SERVICE and sc_observation["process"] == body["process"]
         and sc_observation["state"] == "Stopped" and type(sc_observation["exitCode"]) is int
         and sc_observation["exitCode"] == 0 and type(sc_observation["serviceExit"]) is int
         and sc_observation["serviceExit"] == 0, "PJSR_RECEIPT_SCM_RESULT")
    need(body["bundleSha256"] == bundle_pin and encode(body["registry"]) == encode(r4), "PJSR_RECEIPT_READBACK_DRIFT")
    return {"bundleSha256": bundle_pin, "publicSha256": body["publicSha256"], "receiptSha256": sha256(raw).hexdigest()}
