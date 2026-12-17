"""Validate an aperture seal and the terminal line for the selected request."""
from hashlib import sha256
import json
import re

OPERATION = "BKL046_IGAPS_NATIVE_APERTURE_REPLAY_2003_001"
INPUT_PIN = "d1ef8fda6debe6ec011867077284c7b80d8f6e5203b402595fa61a00daed081f"
PREFIX = "DSG_BKL046_IGAPS_APERTURE_TERMINAL_V1 "
SEAL_NAME = "aperture-seal.json"
SEAL_LIMIT = 131072
HEX = re.compile("[0-9a-f]{64}")
UUID = re.compile("[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
SCOPE = ("operation", "inputManifestSha256", "requestId", "reservation",
         "subjectSha256", "admissionBindingSha256")
MARKER_FIELDS = ("requestId", "reservation", "subjectSha256",
                 "admissionBindingSha256", "sealSha256")


def require(condition, code):
    if not condition:
        raise ValueError(code)


def matches(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "IGAPS_APERTURE_DUPLICATE_FIELD")
        result[key] = value
    return result


def marker(context):
    require(context.get("operation") == OPERATION and context.get("inputManifestSha256") == INPUT_PIN
            and all(matches(UUID, context.get(key)) for key in MARKER_FIELDS[:2])
            and all(matches(HEX, context.get(key)) for key in MARKER_FIELDS[2:]),
            "IGAPS_APERTURE_TERMINAL_SCOPE")
    return PREFIX + " ".join(context[key] for key in MARKER_FIELDS)


def verify_seal(raw, context):
    marker(context)
    require(type(raw) is bytes and 0 < len(raw) <= SEAL_LIMIT
            and sha256(raw).hexdigest() == context["sealSha256"], "IGAPS_APERTURE_TERMINAL_SEAL_PIN")
    seal = json.loads(raw, object_pairs_hook=unique_fields)
    parent = context["originalParent"]
    require(type(seal) is dict and set(seal) == {*SCOPE, "schema", "caseCount", "cases",
            "releaseAuthorized", "pid", "creationFiletime"}
            and seal["schema"] == "BKL046_IGAPS_APERTURE_RESULT_SEAL_V1"
            and all(seal[key] == context[key] for key in SCOPE)
            and type(seal["pid"]) is int and 0 < seal["pid"] < 2**32 and seal["pid"] == parent["pid"]
            and type(seal["creationFiletime"]) is str
            and re.fullmatch("[1-9][0-9]{14,19}", seal["creationFiletime"])
            and seal["creationFiletime"] == parent["creationFiletime"]
            and type(seal["caseCount"]) is int and seal["caseCount"] == 562
            and seal["releaseAuthorized"] is False, "IGAPS_APERTURE_TERMINAL_SEAL_SCOPE")
    cases = seal["cases"]
    require(type(cases) is list and len(cases) == 562 and
            all(type(case) is dict and set(case) == {"id", "sha256"}
                and type(case["id"]) is str and re.fullmatch("[a-zA-Z0-9-]{1,100}", case["id"])
                and matches(HEX, case["sha256"]) for case in cases)
            and len({case["id"] for case in cases}) == 562, "IGAPS_APERTURE_TERMINAL_SEAL_CASES")
    return seal


def transcript(candidates, context):
    wanted = marker(context)
    exact = []
    for candidate in candidates:
        if not isinstance(candidate, str):
            continue
        lines = [line.strip() for line in candidate.splitlines()]
        marks = [line for line in lines if line.startswith(PREFIX.rstrip())]
        if not marks:
            continue
        require(marks == [wanted], "IGAPS_APERTURE_CONSOLE_WRONG_OR_DUPLICATE_MARKER")
        require(not any(token in candidate.casefold() for token in
                        ("access violation", "c0000005", "pcl win32 system exception")),
                "IGAPS_APERTURE_CONSOLE_FAULT")
        exact.append(candidate)
    require(len(exact) == 1, "IGAPS_APERTURE_CONSOLE_MISSING_OR_AMBIGUOUS")
    value = exact[0].encode()
    require(0 < len(value) <= 65536, "IGAPS_APERTURE_CONSOLE_TEXT_BUDGET")
    return value
