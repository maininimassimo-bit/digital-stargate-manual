"""Check the identity and ordering of the prospective 288-slot design."""
import csv
from collections import Counter
import hashlib
from io import StringIO
import json
from pathlib import Path
import runpy
import sys

BASE_PIN = "ad171d0205e0845941adfa05ee8025762de5e27f69751519578d45ba8520791b"
CANDIDATE_PIN = "19de610a4a0ce8e9e785bf09089d729a62102e01b19f7b4381fc18451f688fbb"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def rows(raw):
    return list(csv.DictReader(StringIO(raw.decode("utf-8"))))


def verify(baseline, candidate, capture):
    need(len(baseline) == 240 and len(candidate) == 288, "DESIGN_SLOT_COUNT")
    order = [(int(row["session"]), int(row["reviewOrder"])) for row in candidate]
    need(order == [(session, position) for session in (1, 2) for position in range(1, 145)],
         "DESIGN_ORDER")
    need(len({row["expectedLeaf"].casefold() for row in candidate}) == 288, "DUPLICATE_SLOT")
    original = [row for row in candidate if row["slotOrigin"] == "existing"]
    projected = [{key: row[key] for key in baseline[0]} for row in original]
    def slot_key(row):
        return tuple(int(row[key]) for key in ("session", "blockSequence", "frame"))

    need(projected == sorted(baseline, key=slot_key), "BASELINE_PROJECTION")
    need(Counter(row["session"] for row in candidate) == {"1": 144, "2": 144}, "SESSION_COUNT")
    need(len(capture) == 288, "CAPTURE_SLOT_COUNT")
    need([row["expectedLeaf"] for row in candidate] == capture, "CAPTURE_SLOT_ORDER")


def refusal(call, expected):
    try:
        call()
    except ValueError as exc:
        need(str(exc) == expected, str(exc))
        return expected
    raise AssertionError(f"Unexpected acceptance for {expected}")


def main():
    base_path, candidate_path, old_join, old_clock, output = map(Path, sys.argv[1:])
    base_raw, candidate_raw = base_path.read_bytes(), candidate_path.read_bytes()
    need(hashlib.sha256(base_raw).hexdigest() == BASE_PIN, "BASELINE_PIN")
    need(hashlib.sha256(candidate_raw).hexdigest() == CANDIDATE_PIN, "CANDIDATE_PIN")
    baseline, candidate = rows(base_raw), rows(candidate_raw)
    capture = [row["expectedLeaf"] for row in candidate]
    verify(baseline, candidate, capture)
    swapped = capture.copy()
    swapped[0], swapped[1] = swapped[1], swapped[0]
    changed = [dict(row) for row in candidate]
    changed[0]["durationLabel"] = "D2"
    duplicate = [dict(row) for row in candidate]
    duplicate[-1]["expectedLeaf"] = duplicate[0]["expectedLeaf"].lower()
    legacy_join = runpy.run_path(str(old_join))["join_slots"]
    legacy_clock = runpy.run_path(str(old_clock))["validate"]
    negatives = {
        "omittedCapture": refusal(lambda: verify(baseline, candidate, capture[:-1]), "CAPTURE_SLOT_COUNT"),
        "swappedCapture": refusal(lambda: verify(baseline, candidate, swapped), "CAPTURE_SLOT_ORDER"),
        "changedLegacyDuration": refusal(lambda: verify(baseline, changed, capture), "BASELINE_PROJECTION"),
        "duplicateSlot": refusal(lambda: verify(baseline, duplicate, capture), "DUPLICATE_SLOT"),
        "legacyCapture": refusal(lambda: legacy_join(candidate_raw, []), "CAPTURE_ROSTER_PIN"),
        "legacyClock": refusal(lambda: legacy_clock(candidate_raw, b"", b"", tolerance_us=1000,
                                                     rate_error_ppm=4), "F06_CLOCK_ROSTER_PIN"),
    }
    result = {"reviewBaselineSha256": BASE_PIN, "candidateSha256": CANDIDATE_PIN,
              "preservedSlots": 240, "additionalSlots": 48, "reviewOnly": True,
              "nativeAdmission": False, "cameraDataUsed": False, "refusals": negatives}
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()