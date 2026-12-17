"""Read the job budget from exact, formally reviewed operation-plan bytes."""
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
