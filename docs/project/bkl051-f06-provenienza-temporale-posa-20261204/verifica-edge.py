"""Bound F06 exposure times from declared hardware edges and monotonic clock anchors."""
import argparse
from bisect import bisect_right
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import re

ROSTER_PIN = "2aef6057de3920919efb55b785129359dfd6518a5b7473417cb9f76959cfa877"
PIN = re.compile(r"[0-9a-f]{64}")
HOST_CLOCK = "windows_qpc"
EDGE_SOURCE = "independent_sensor_exposure_active_monitor"

def need(ok, code):
    if not ok:
        raise ValueError(code)

def sha(raw):
    return sha256(raw).hexdigest()

def unique_object(items):
    result = {}
    for key, value in items:
        need(key not in result, "F06_CLOCK_DUPLICATE_JSON_FIELD")
        result[key] = value
    return result

def read_document(raw):
    return json.loads(raw, object_pairs_hook=unique_object)

def integer(value, *, positive=False):
    need(type(value) is int and (value > 0 if positive else value >= 0), "F06_CLOCK_INTEGER")
    return value

def interval(values):
    need(type(values) is list and len(values) == 2, "F06_CLOCK_INTERVAL")
    lo, hi = map(integer, values)
    need(lo <= hi, "F06_CLOCK_INTERVAL")
    return lo, hi

class Clock:
    def __init__(self, record):
        need(record["hostClock"] == HOST_CLOCK and record["edgeSource"] == EDGE_SOURCE,
             "F06_CLOCK_SOURCE")
        need(PIN.fullmatch(record["monitorOriginalSha256"]) and PIN.fullmatch(record["clockAlignmentAttestationSha256"]) and
             record["monitorOriginalSha256"] != record["clockAlignmentAttestationSha256"], "F06_CLOCK_SOURCE_PIN")
        self.host_hz = integer(record["hostFrequencyHz"], positive=True)
        reference_hz = integer(record["monitorFrequencyHz"], positive=True)
        self.origin = integer(record["sessionOriginHostQpc"])
        drift = integer(record["rateErrorPpm"])
        need(drift < 1_000_000, "F06_CLOCK_DRIFT")
        central = Fraction(self.host_hz, reference_hz)
        self.rate = tuple(central * (1 + Fraction(sign * drift, 1_000_000)) for sign in (-1, 1))
        self.anchors = [(integer(a["monitorTick"]), interval(a["hostQpcBracket"])) for a in record["anchors"]]
        self.ref = [ref for ref, _ in self.anchors]
        need(len(self.ref) >= 2 and all(b > a for a, b in zip(self.ref, self.ref[1:])),
             "F06_CLOCK_ANCHOR_ORDER")
        # Carry forward the feasible clock range, then propagate the last anchor back.
        # This rejects inconsistencies across more than just one adjacent pair.
        for indices, direction in ((range(1, len(self.ref)), -1), (range(len(self.ref) - 2, -1, -1), 1)):
            for i in indices:
                other, bounds = self.anchors[i + direction]
                ref, supplied = self.anchors[i]
                self.anchors[i] = ref, self.intersection(supplied, self.project(bounds, ref - other))

    def project(self, bounds, delta):
        from_ref = sorted(rate * delta for rate in self.rate)
        return bounds[0] + from_ref[0], bounds[1] + from_ref[1]

    @staticmethod
    def intersection(a, b):
        lo, hi = max(a[0], b[0]), min(a[1], b[1])
        need(lo <= hi, "F06_CLOCK_ANCHOR_INCONSISTENT")
        return lo, hi

    def host_at(self, tick):
        need(self.ref[0] <= tick <= self.ref[-1], "F06_CLOCK_EDGE_UNBRACKETED")
        j = bisect_right(self.ref, tick) - 1
        if self.ref[j] == tick:
            return self.anchors[j][1]
        a, pa = self.anchors[j]
        b, pb = self.anchors[j + 1]
        return self.intersection(self.project(pa, tick - a), self.project(pb, tick - b))

    def edge(self, bracket):
        left, right = interval(bracket)
        return self.host_at(left)[0], self.host_at(right)[1]

    def millis(self, bounds):
        return tuple((Fraction(end) - self.origin) * 1000 / self.host_hz for end in bounds)

def band(bounds, declared, tolerance, code):
    integer(declared)
    need(declared - tolerance <= bounds[0] <= bounds[1] <= declared + tolerance, code)

def gap_between(previous, following):
    return following[0] - previous[1], following[1] - previous[0]

def measured(frame, evidence, clock, tolerance):
    need(evidence["originalName"] == frame["name"] and evidence["originalSha256"] == frame["sha256"]
         and PIN.fullmatch(frame["sha256"]), "F06_CLOCK_FRAME_BINDING")
    s = clock.edge(evidence["startMonitorBracket"])
    e = clock.edge(evidence["endMonitorBracket"])
    call, returned, ready = map(integer, (evidence["hostCommandQpc"], evidence["hostReturnQpc"], evidence["hostReadyQpc"]))
    need(call <= returned <= ready and call <= s[0] <= s[1] < e[0] <= e[1] <= ready,
         "F06_CLOCK_EDGE_HOST_ORDER")
    start_ms, end_ms = clock.millis(s), clock.millis(e)
    band(start_ms, frame["startMs"], tolerance, "F06_CLOCK_START_OUTSIDE_TOLERANCE")
    band(end_ms, frame["endMs"], tolerance, "F06_CLOCK_END_OUTSIDE_TOLERANCE")
    band(gap_between(start_ms, end_ms), frame["exposureMs"], 2*tolerance, "F06_CLOCK_DURATION_OUTSIDE_TOLERANCE")
    return start_ms, end_ms

def validate(roster_raw, telemetry_raw, evidence_raw, *, tolerance_us, rate_error_ppm):
    need(sha(roster_raw) == ROSTER_PIN, "F06_CLOCK_ROSTER_PIN")
    roster = list(csv.DictReader(StringIO(roster_raw.decode("utf-8"))))
    telemetry, evidence = map(read_document, (telemetry_raw, evidence_raw))
    need(evidence["schema"] == "BKL051_F06_DECLARED_PHYSICAL_EDGE_EVIDENCE_V1"
         and evidence["telemetrySha256"] == sha(telemetry_raw), "F06_CLOCK_TELEMETRY_PIN")
    tolerance = Fraction(integer(tolerance_us, positive=True), 1000)
    need(integer(evidence["toleranceUs"], positive=True) == tolerance_us, "F06_CLOCK_TOLERANCE_POLICY")
    integer(rate_error_ppm)
    need([s["session"] for s in telemetry] == [1, 2] and
         [s["session"] for s in evidence["sessions"]] == [1, 2], "F06_CLOCK_SESSION_ID")
    need(len(roster) == 240, "F06_CLOCK_SLOT_COUNT")
    summary = []
    count = 0
    for observed, witness in zip(telemetry, evidence["sessions"], strict=True):
        session = observed["session"]
        need(observed["clockAlignmentAttestationSha256"] == witness["clockAlignmentAttestationSha256"],
             "F06_CLOCK_ATTESTATION_BINDING")
        need(integer(witness["rateErrorPpm"]) == rate_error_ppm, "F06_CLOCK_RATE_POLICY")
        clock = Clock(witness)
        frames = []
        for sequence, block in enumerate(observed["blocks"], 1):
            for i, frame in enumerate((block["prior"], *block["frames"])):
                frames.append((sequence, block["id"], i, frame))
        slots = [slot for slot in roster if int(slot["session"]) == session]
        need(len(slots) == len(frames) == len(witness["frames"]) == 120, "F06_CLOCK_SLOT_COUNT")
        previous_end = None
        widths, gap_widths = [], []
        for slot, (seq, bid, index, frame), edge in zip(slots, frames, witness["frames"], strict=True):
            actual = (seq, bid, index)
            need(actual == (int(slot["blockSequence"]), slot["blockId"], int(slot["frame"])) and
                 actual == (edge["blockSequence"], edge["blockId"], edge["frame"]), "F06_CLOCK_SLOT_BINDING")
            start, end = measured(frame, edge, clock, tolerance)
            if previous_end is not None:
                gap = gap_between(previous_end, start)
                need(gap[0] > 0, "F06_CLOCK_FRAMES_OVERLAP")
                if index == 1:
                    gap_widths.append(gap[1] - gap[0])
            previous_end = end
            widths.extend(endpoints[1] - endpoints[0] for endpoints in (start, end))
            count += 1
        summary.append({"session": session, "checkedFrames": len(frames),
                        "checkedPriorToFirstGaps": len(gap_widths),
                        "maxEdgeIntervalWidthMs": float(max(widths)),
                        "maxPriorToFirstGapIntervalWidthMs": float(max(gap_widths))})
    return {"schema": "BKL051_F06_EXPOSURE_EDGE_PREFLIGHT_V1", "checkedFrames": count,
            "sessions": summary, "telemetrySha256": sha(telemetry_raw), "evidenceSha256": sha(evidence_raw),
            "declaredEvidenceConsistent": True, "monitorOriginAuthenticatedHere": False,
            "cryptographicAttestationsVerified": False, "admissionRequested": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("roster", "telemetry", "evidence", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--tolerance-us", type=int, required=True)
    parser.add_argument("--rate-error-ppm", type=int, required=True)
    args = parser.parse_args()
    result = validate(*(p.read_bytes() for p in (args.roster, args.telemetry, args.evidence)),
                      tolerance_us=args.tolerance_us, rate_error_ppm=args.rate_error_ppm)
    with args.output.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False), file=f)
