"""Validate supplied Stream34 guardian evidence without performing admission."""

from datetime import datetime, timezone
from hashlib import sha256
import json
import re


OPERATION = "BKL046_NATIVE_STREAM_HASH_WITNESS_DSG_SHARED_001"
R4_MANIFEST_SHA256 = "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150"
RETIRED = {
    "0739553e-3773-462e-a6d2-8671a44dee43",
    "ea2a08ea-c95c-44d3-b961-52aa8bf1b9d2",
}
EPOCH = datetime(1601, 1, 1, tzinfo=timezone.utc)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "DUPLICATE_RECORD_FIELD")
        result[key] = value
    return result


def record(raw, fields):
    require(type(raw) is bytes and 0 < len(raw) <= 4096, "INVALID_RECORD_BYTES")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    require(type(value) is dict and set(value) == fields, "INVALID_RECORD_FIELDS")
    return value


def filetime(value):
    require(type(value) is str, "INVALID_UTC_TIME")
    instant = datetime.fromisoformat(value)
    require(instant.utcoffset() == timezone.utc.utcoffset(instant), "INVALID_UTC_OFFSET")
    delta = instant - EPOCH
    ticks = (delta.days * 86400 + delta.seconds) * 10000000 + delta.microseconds * 10
    require(0 < ticks < 2**64, "INVALID_UTC_FILETIME")
    return ticks


def identity(value):
    require(type(value) is dict and set(value) == {
        "pid", "creationFiletime", "parentPid", "alive"
    }, "INVALID_PROCESS_FACTS")
    require(value["alive"] is True, "PROCESS_NOT_LIVE")
    for name in ("pid", "parentPid"):
        require(type(value[name]) is int and 0 < value[name] < 2**32, "INVALID_PROCESS_PID")
    birth = value["creationFiletime"]
    require(type(birth) is int and 0 < birth < 2**64, "INVALID_PROCESS_FILETIME")
    return value


def validate(active_raw, acquired_raw, original_raw, guardian_ack, *,
             operator, guardian, scientific_parent, observed_at):
    """Compare a single observation from separately qualified evidence producers."""
    active = record(active_raw, {
        "protocol", "milestone", "operation", "reservation", "coordinatorPid", "startedUTC"
    })
    require(type(acquired_raw) is bytes and acquired_raw == active_raw, "ACQUIRED_RECORD_MISMATCH")
    require(active["protocol"] == "DSG_PI_SERIAL_V1" and active["milestone"] == "BKL-046"
            and active["operation"] == OPERATION, "FOREIGN_OPERATION")
    reservation = active["reservation"]
    require(type(reservation) is str and re.fullmatch(
        r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
        reservation
    ) is not None, "INVALID_RESERVATION")
    require(reservation not in RETIRED, "RETIRED_RESERVATION")
    original = record(original_raw, {"pid", "creationFiletime", "callerPid"})
    parent, custodian, caller = map(identity, (scientific_parent, guardian, operator))
    require(len({parent["pid"], custodian["pid"], caller["pid"]}) == 3, "PROCESS_ROLES_OVERLAP")
    require(type(active["coordinatorPid"]) is int and active["coordinatorPid"] == custodian["pid"],
            "GUARDIAN_PID_MISMATCH")
    require(parent["parentPid"] == custodian["parentPid"] == caller["pid"],
            "PROCESSES_NOT_CHILDREN_OF_OPERATOR")
    require(all(type(original[key]) is int for key in original) and original == {
        "pid": parent["pid"], "creationFiletime": parent["creationFiletime"],
        "callerPid": caller["pid"]
    }, "ORIGINAL_HANDLE_RECORD_MISMATCH")
    require(type(guardian_ack) is dict and type(guardian_ack.get("pid")) is int
            and type(guardian_ack.get("callerPid")) is int and guardian_ack == {
                "status": "ORIGINAL_BOUND", "pid": parent["pid"],
                "creationFiletime": str(parent["creationFiletime"]), "callerPid": caller["pid"]
            }, "ORIGINAL_BOUND_ACK_MISMATCH")
    started, observed = filetime(active["startedUTC"]), filetime(observed_at)
    require(caller["creationFiletime"] <= custodian["creationFiletime"] <= started
            <= parent["creationFiletime"] <= observed, "PROCESS_CREATION_ORDER_MISMATCH")
    return {
        "schema": "BKL046_STREAM34_GUARDIAN_CONTEXT_DRAFT_V1",
        "operation": OPERATION,
        "reservation": reservation,
        "commonR4ManifestSha256": R4_MANIFEST_SHA256,
        "activeSha256": sha256(active_raw).hexdigest(),
        "originalSha256": sha256(original_raw).hexdigest(),
        "originalParent": {"pid": parent["pid"], "creationFiletime": str(parent["creationFiletime"])},
        "guardianPid": custodian["pid"],
        "operatorPid": caller["pid"],
        "nativeAdmissionGrantedByThisFunction": False,
    }
