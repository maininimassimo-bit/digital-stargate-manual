"""Verify the candidate execution limits against the exact review subject."""

from dataclasses import dataclass
from hashlib import sha256

from pubblica import decode


@dataclass(frozen=True)
class TimeBudget:
    profile: int
    spfc: int
    mgc: int
    overall: int


def load_budget(raw, expected_sha256, plan_sha256):
    if not isinstance(raw,bytes) or sha256(raw).hexdigest()!=expected_sha256:
        raise ValueError("DECAM_NATIVE_TIME_BUDGET_PIN")
    data=decode(raw)
    caps={"profileSeconds":60,"spfcSeconds":120,"mgcSeconds":240,"parentOverallSeconds":1200}
    if (set(data)!=set(caps)|{"schema","planSha256"}
        or data["schema"]!="BKL046_DECAM_ORION_NATIVE_TIME_BUDGET_V1"
        or data["planSha256"]!=plan_sha256
        or any(type(data[key]) is not int or not 1<=data[key]<=cap for key,cap in caps.items())):
        raise ValueError("DECAM_NATIVE_TIME_BUDGET_SCOPE")
    return TimeBudget(*(data[key] for key in caps))
