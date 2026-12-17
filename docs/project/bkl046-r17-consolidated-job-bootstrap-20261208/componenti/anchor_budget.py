"""Share one live, conservative budget origin for the scoped execution."""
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
