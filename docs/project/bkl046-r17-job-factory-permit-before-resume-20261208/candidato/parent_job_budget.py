"""Receive the original custodian's transferred handles on dedicated startup pipes."""
import json
import os

from .launch_custody import OriginalLaunchCustody, parse_handle
from .job_api import ExtendedLimits, checked, query_job
import ctypes
from hashlib import sha256
from .anchor_budget import from_packet, utc_now
import time
from .revocation_event import require_not_revoked

_LIMIT = 4096


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("R4_LAUNCH_HANDOFF_DUPLICATE_KEY")
        result[key] = value
    return result


def accept_and_confirm(*, reviewed_seconds):
    with os.fdopen(4, "rb") as source:
        frame = source.read(_LIMIT + 1)
    if not 0 < len(frame) <= _LIMIT or frame.count(b"\n") != 1 or not frame.endswith(b"\n"):
        raise ValueError("R4_LAUNCH_HANDOFF_FRAME")
    value = json.loads(frame.decode("ascii"), object_pairs_hook=unique)
    if type(value) is not dict or set(value) != {"protocol", "expected", "packet", "job"} or \
            value["protocol"] != "DSG_PI_LAUNCH_JOB_HANDOFF_V1":
        raise ValueError("R4_LAUNCH_HANDOFF_SCHEMA")
    expected = value["expected"]
    if type(expected) is not dict or set(expected) != {"operation", "reservation", "guardian", "lock"}:
        raise ValueError("R4_LAUNCH_HANDOFF_EXPECTED")
    for item in ("guardian", "lock"):
        if type(expected[item]) is not list or len(expected[item]) != 2:
            raise ValueError("R4_LAUNCH_HANDOFF_EXPECTED_" + item)
    if (type(expected["guardian"][0]) is not int or expected["guardian"][0] <= 0 or
            any(type(value) is not str for value in (expected["operation"], expected["reservation"],
                                                    expected["guardian"][1], *expected["lock"]))):
        raise ValueError("R4_LAUNCH_HANDOFF_EXPECTED_TYPES")
    custody = OriginalLaunchCustody(
        value["packet"], operation=expected["operation"], reservation=expected["reservation"],
        guardian=tuple(expected["guardian"]), lock=tuple(expected["lock"]))
    job = value["job"]
    if type(job) is not dict or set(job) != {"protocol", "handle", "budget", "revocation"} or job["protocol"] != "DSG_PI_TEMPORARY_JOB_HANDLE_V2":
        raise ValueError("R4_LAUNCH_HANDOFF_JOB_SCHEMA")
    handle = parse_handle(job["handle"])
    revocation=parse_handle(job["revocation"])
    if handle in {custody.lock[0], custody.guardian[0],revocation} or revocation in {custody.lock[0],custody.guardian[0]}:
        raise ValueError("R4_LAUNCH_HANDOFF_JOB_HANDLE_ALIAS")
    custody.api.require_private(handle)
    custody.api.require_private(revocation)
    limits = ExtendedLimits()
    checked(query_job(handle, 9, ctypes.byref(limits), ctypes.sizeof(limits), None))
    if limits.basic.flags != 0x2000:
        raise ValueError("R4_LAUNCH_HANDOFF_JOB_LIMITS")
    custody.require_live()
    budget_packet = job["budget"]
    anchor = from_packet(budget_packet, operation=expected["operation"], reservation=expected["reservation"],
                         guardian=tuple(expected["guardian"]), reviewed_seconds=reviewed_seconds)
    def require_execution():
        custody.require_live()
        require_not_revoked(revocation)
        if anchor.left_ns(time.monotonic_ns(),utc_now())<=0:
            raise RuntimeError('R4_JOB_EXECUTION_BUDGET_EXPIRED_KEEP_RESERVATION')
    require_execution()
    handoff_sha = sha256(json.dumps(job,sort_keys=True,separators=(",",":")).encode("ascii")).hexdigest()
    response = (json.dumps({"status":"LAUNCH_CUSTODY_ACCEPTED", "jobValidated":True, "jobSha256":handoff_sha, "operation":expected["operation"],
                            "reservation":expected["reservation"]}, separators=(",",":")) + "\n").encode("ascii")
    with os.fdopen(5, "wb", buffering=0) as sink:
        if sink.write(response) != len(response):
            raise OSError("R4_LAUNCH_HANDOFF_ACK_WRITE")
    return custody, handle, anchor, revocation, require_execution
