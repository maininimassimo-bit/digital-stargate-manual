"""Evaluate a coverage control after the launcher authenticates its evidence.

The launcher must verify producer identity, admission, file custody and receipt
signatures before passing the plan and records here. This module has no I/O and
never authorizes an invocation or scientific closure.
"""
from hashlib import sha256
import re


DIGEST = re.compile(r"[0-9a-f]{64}")
SHARED = ("operation", "reservation", "session", "settingsSha256", "catalogSha256", "pixInsightSha256")
UNIQUE = ("invocation", "inputSha256", "spfcReceiptSha256")
CAUSES = {"EXPLICIT_NO_REFERENCE_COVERAGE", "FIELD_RATIO_REJECTED", "OTHER_FAILURE"}


def _scope(record):
    return record["scope"]


def _validate_pair(positive, negative, fields):
    a, b = _scope(positive), _scope(negative)
    if (a["field"], b["field"]) != fields:
        raise ValueError("MARS_WRONG_FIELDS")
    if any(a[k] != b[k] for k in SHARED):
        raise ValueError("MARS_PAIR_SCOPE_DRIFT")
    if any(not a[k] or not b[k] for k in ("operation", "reservation", "session", "invocation")):
        raise ValueError("MARS_SCOPE_EMPTY")
    for record in (a, b):
        for key in ("settingsSha256", "catalogSha256", "pixInsightSha256",
                    "inputSha256", "spfcReceiptSha256"):
            if not DIGEST.fullmatch(record[key]):
                raise ValueError("MARS_PIN_FORMAT")
    if any(a[k] == b[k] for k in UNIQUE):
        raise ValueError("MARS_PAIR_REUSED_IDENTITY")


def _native_valid(record):
    execution, validity = record["executeGlobal"], record["isValid"]
    if type(execution) is not bool or type(validity) is not bool:
        raise ValueError("MARS_NATIVE_STATUS_FORMAT")
    return execution and validity


def _check_console(record, raw):
    if type(raw) is not bytes or sha256(raw).hexdigest() != record["consoleSha256"]:
        raise ValueError("MARS_CONSOLE_BYTES")
    return raw.splitlines()


def _cause(record, console_lines, reviewed_rules):
    verdict = record.get("terminalDiagnostic")
    if verdict is None:
        return None
    if verdict["scope"] != _scope(record) or verdict["consoleSha256"] != record["consoleSha256"]:
        raise ValueError("MARS_DIAGNOSTIC_SCOPE")
    index = verdict["lineIndex"]
    if type(index) is not int or not 0 <= index < len(console_lines):
        raise ValueError("MARS_DIAGNOSTIC_LINE")
    line = console_lines[index]
    matches = [(i, reviewed_rules[raw]) for i, raw in enumerate(console_lines)
               if raw in reviewed_rules]
    # A second recognized terminal diagnostic is ambiguous.
    if len(matches) != 1 or matches[0][0] != index:
        return None
    return reviewed_rules[line]


def evaluate_pair(positive, negative, *, positive_console, negative_console,
                  model_bytes, model_readback, reviewed_rules, fields=("IC1805", "M20")):
    _validate_pair(positive, negative, fields)
    if any(type(line) is not bytes or not line or len(line.splitlines()) != 1 or
           line.splitlines()[0] != line or cause not in CAUSES
           for line, cause in reviewed_rules.items()):
        raise ValueError("MARS_DIAGNOSTIC_RULE")
    a_console = _check_console(positive, positive_console)
    b_console = _check_console(negative, negative_console)
    if positive["consoleSha256"] == negative["consoleSha256"]:
        raise ValueError("MARS_CONSOLE_REUSED")
    a_valid, b_valid = _native_valid(positive), _native_valid(negative)
    if not a_valid:
        cause = _cause(positive, a_console, reviewed_rules)
        return ("POSITIVE_GEOMETRIC_FIELD_LIMIT" if cause == "FIELD_RATIO_REJECTED"
                else "NO_VALID_POSITIVE")
    if model_readback is None:
        return "NO_VALID_POSITIVE"
    if model_readback["scope"] != _scope(positive):
        raise ValueError("MARS_MODEL_SCOPE")
    if type(model_bytes) is not bytes or not model_bytes:
        raise ValueError("MARS_MODEL_BYTES")
    if sha256(model_bytes).hexdigest() != positive["modelSha256"] or (
        model_readback["modelSha256"] != positive["modelSha256"]
    ):
        raise ValueError("MARS_MODEL_BYTES")
    if model_readback["readWithoutNormalization"] is not True:
        return "NO_VALID_POSITIVE"
    positive_end = positive["endOrdinal"]
    read_end = model_readback["endOrdinal"]
    negative_start = negative["startOrdinal"]
    if any(type(n) is not int or n < 0 for n in (positive_end, read_end, negative_start)) or (
        not positive_end < read_end < negative_start
    ):
        raise ValueError("MARS_MODEL_READBACK_ORDER")
    if b_valid:
        return "NEGATIVE_UNEXPECTED_MODEL"
    cause = _cause(negative, b_console, reviewed_rules)
    return ("NEGATIVE_COVERAGE_DIAGNOSTIC_PASS" if cause == "EXPLICIT_NO_REFERENCE_COVERAGE"
            else "NEGATIVE_CAUSE_UNPROVEN")
