"""Read and validate the reviewed plan and one original guardian job handoff."""
import ctypes
from hashlib import sha256
import json
import os

from .launch_custody import (OriginalLaunchCustody, parse_handle, ExtendedLimits,
                             checked, query_job, require_not_revoked)

from dataclasses import dataclass
import datetime as dt
import re
import time

UTC = dt.timezone.utc
NS = 1000000000
RULE = "DSG_PI_ORIGINAL_EXECUTION_BUDGET_ANCHOR_V1"


def need(ok, reason):
    if not ok:
        raise ValueError("R4_BUDGET_ANCHOR_" + reason)


def utc_now():
    return dt.datetime.now(UTC)


def format_utc(value):
    need(type(value) is dt.datetime and value.tzinfo is UTC,"UTC")
    return value.isoformat(timespec="microseconds").replace("+00:00","Z")


def utc(text):
    need(type(text) is str and
         re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z",text) is not None,"UTC_ENCODING")
    value=dt.datetime.fromisoformat(text)
    need(format_utc(value)==text,"UTC_CANONICAL")
    return value


def ns(text):
    need(type(text) is str and re.fullmatch(r"[1-9][0-9]{0,18}",text) is not None,"COUNTER_ENCODING")
    result=int(text)
    need(result<2**63,"COUNTER_RANGE")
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
        need(type(now_ns) is int and self.origin_ns<=now_ns<2**63,"LIVE_COUNTER")
        need(type(now_utc) is dt.datetime and now_utc.tzinfo is UTC and now_utc>=self.origin_wall,"LIVE_UTC")
        delta=self.wall_deadline-now_utc
        utc_left=((delta.days*86400+delta.seconds)*NS+delta.microseconds*1000)
        return min(self.deadline_ns-now_ns,utc_left)


def from_packet(packet, *, operation, reservation, guardian, reviewed_seconds):
    need(type(packet) is dict and set(packet)=={"protocol","operation","reservation","guardian",
          "originNs","originUtc","seconds"},"SCHEMA")
    need(type(operation) is str and re.fullmatch(r"[a-f0-9]{32}",operation) is not None and
         type(reservation) is str and re.fullmatch(r"[a-f0-9-]{36}",reservation) is not None and
         type(guardian) is tuple and len(guardian)==2 and type(guardian[0]) is int and guardian[0]>0,
         "SCOPE_SHAPE")
    ns(guardian[1])
    need(packet["protocol"]==RULE and packet["operation"]==operation and
         packet["reservation"]==reservation and type(packet["guardian"]) is list and
         len(packet["guardian"])==2 and type(packet["guardian"][0]) is int and
         packet["guardian"]==list(guardian),"ORIGINAL_SCOPE")
    need(type(reviewed_seconds) is int and 1<=reviewed_seconds<=3600 and
         type(packet["seconds"]) is int and packet["seconds"]==reviewed_seconds,"REVIEWED_DURATION")
    value=Anchor(operation,reservation,guardian,ns(packet["originNs"]),utc(packet["originUtc"]),reviewed_seconds)
    need(value.origin_ns % NS == 0 and value.deadline_ns<2**63,"CONSERVATIVE_COUNTER_GRID")
    return value


def capture(*, operation,reservation,guardian,reviewed_seconds, monotonic_ns=time.monotonic_ns,wall=utc_now):
    # The counter is sampled first so capturing the wall clock cannot extend it.
    start=(monotonic_ns()//NS)*NS
    wall_start=wall()
    anchor=from_packet(dict(protocol=RULE,operation=operation,reservation=reservation,guardian=list(guardian),
                            originNs=str(start),originUtc=format_utc(wall_start),seconds=reviewed_seconds),
                       operation=operation,reservation=reservation,guardian=guardian,
                       reviewed_seconds=reviewed_seconds)
    need(anchor.left_ns(monotonic_ns(),wall())>0,"EXPIRED_AT_CAPTURE")
    return anchor


def attach_to_parent(anchor, budget_type, *, monotonic_ns=time.monotonic_ns, wall=utc_now):
    need(anchor.left_ns(monotonic_ns(),wall())>0,"EXPIRED_BEFORE_PARENT")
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
    need(not first_counter and not first_wall and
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
            need(self.last_counter<=counter and self.last_wall<=wall,"CLOCK_REVERSED")
            remaining=self.anchor.left_ns(counter,wall)
            self.last_counter=counter
            self.last_wall=wall
            need(remaining>0,"GUARDIAN_EXPIRED")
            return remaining
        except BaseException as error:
            self.failed=error
            raise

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
