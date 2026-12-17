"""Receive the original custodian's transferred handles on dedicated startup pipes."""
import json
import os

from launch_custody import OriginalLaunchCustody

_LIMIT = 4096


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("R4_LAUNCH_HANDOFF_DUPLICATE_KEY")
        result[key] = value
    return result


def accept_and_confirm():
    with os.fdopen(4, "rb") as source:
        frame = source.read(_LIMIT + 1)
    if not 0 < len(frame) <= _LIMIT or frame.count(b"\n") != 1 or not frame.endswith(b"\n"):
        raise ValueError("R4_LAUNCH_HANDOFF_FRAME")
    value = json.loads(frame.decode("ascii"), object_pairs_hook=unique)
    if type(value) is not dict or set(value) != {"protocol", "expected", "packet"} or \
            value["protocol"] != "DSG_PI_LAUNCH_HANDOFF_V1":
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
    response = (json.dumps({"status":"LAUNCH_CUSTODY_ACCEPTED", "operation":expected["operation"],
                            "reservation":expected["reservation"]}, separators=(",",":")) + "\n").encode("ascii")
    with os.fdopen(5, "wb", buffering=0) as sink:
        if sink.write(response) != len(response):
            raise OSError("R4_LAUNCH_HANDOFF_ACK_WRITE")
    return custody
