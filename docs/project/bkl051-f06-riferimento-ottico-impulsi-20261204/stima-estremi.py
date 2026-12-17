"""Bound a contiguous exposure from bounded optical pulses and patch photometry."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

PIN = re.compile(r"[0-9a-f]{64}")

def require(valid, code):
    if not valid:
        raise ValueError(code)

def whole(x):
    require(type(x) is int and x >= 0, "F06_OPTICAL_INTEGER")
    return x

def interval(values):
    require(type(values) is list and len(values) == 2, "F06_OPTICAL_INTERVAL")
    a, b = map(whole, values)
    require(a <= b, "F06_OPTICAL_INTERVAL")
    return Fraction(a), Fraction(b)

def object_pairs(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, "F06_OPTICAL_DUPLICATE_FIELD")
        out[key] = value
    return out

def clip(vertices, a, b, limit):
    """Intersect a polygon with a*start + b*end <= limit using rational arithmetic."""
    out = []
    if not vertices:
        return out
    previous = vertices[-1]
    prev_delta = a * previous[0] + b * previous[1] - limit
    for point in vertices:
        delta = a * point[0] + b * point[1] - limit
        if (prev_delta <= 0) != (delta <= 0):
            t = prev_delta / (prev_delta - delta)
            out.append(tuple(x + t * (y - x) for x, y in zip(previous, point, strict=True)))
        if delta <= 0:
            out.append(point)
        previous, prev_delta = point, delta
    return out

def affine_overlap(start_test, end_test, pulse):
    lo, hi = pulse
    # Return the affine expression for min(end, hi) - max(start, lo).
    # Clipping below accounts for its outer max with zero.
    return (-1 if start_test >= lo else 0,
            1 if end_test <= hi else 0,
            (hi if end_test > hi else 0) - (lo if start_test < lo else 0))

def cells(window, split):
    lo, hi = window
    edges = [lo, *sorted({t for t in split if lo < t < hi}), hi]
    return list(zip(edges, edges[1:]))

def parse_pulse(p):
    require(p["responseModel"] == "bounded_constant_rate_independent_patch", "F06_OPTICAL_RESPONSE_MODEL")
    require(p["photometryStatus"] == "linear_unsaturated_calibrated", "F06_OPTICAL_PHOTOMETRY_STATE")
    lead, trail = interval(p["startTick"]), interval(p["endTick"])
    require(lead[1] < trail[0], "F06_OPTICAL_PULSE_EDGE_ORDER")
    signal, rate = interval(p["backgroundSubtractedSignal"]), interval(p["signalPerTick"])
    require(rate[0] > 0, "F06_OPTICAL_RATE")
    return (lead[0], trail[1]), (lead[1], trail[0]), (signal[0] / rate[1], signal[1] / rate[0])

def solve(policy_raw, observation_raw):
    policy, obs = (json.loads(raw, object_pairs_hook=object_pairs) for raw in (policy_raw, observation_raw))
    require(policy["schema"] == "BKL051_F06_OPTICAL_PULSE_POLICY_V1" and
            obs["schema"] == "BKL051_F06_OPTICAL_PULSE_FRAME_V1", "F06_OPTICAL_SCHEMA")
    require(obs["policySha256"] == sha256(policy_raw).hexdigest(), "F06_OPTICAL_POLICY_PIN")
    require(policy["integrationModel"] == "single_contiguous_gate" and
            all(obs[k] == policy[k] for k in ("counterId", "frequencyHz", "patchCalibrationSha256")),
            "F06_OPTICAL_SCOPE")
    hz = whole(policy["frequencyHz"])
    require(hz > 0 and all(PIN.fullmatch(obs[key]) for key in ("patchCalibrationSha256", "cameraFrameSha256",
                                                              "photodiodeLogSha256", "patchFluxRecordSha256")),
            "F06_OPTICAL_ORIGINAL_PINS")
    require(len({obs[key] for key in ("patchCalibrationSha256", "cameraFrameSha256",
                                     "photodiodeLogSha256", "patchFluxRecordSha256")}) == 4,
            "F06_OPTICAL_SOURCE_REUSE")
    pulses = obs["pulses"]
    require(2 <= len(pulses) <= 64, "F06_OPTICAL_PULSE_COUNT")
    require(all(type(p["id"]) is str and p["id"] and type(p["patchId"]) is str and p["patchId"] for p in pulses)
            and len({p["id"] for p in pulses}) == len({p["patchId"] for p in pulses}) == len(pulses),
            "F06_OPTICAL_PATCH_REUSE")
    measured = [parse_pulse(p) for p in pulses]
    require(all(x[0][1] <= y[0][0] for x, y in zip(measured, measured[1:])), "F06_OPTICAL_PULSE_ORDER")
    require(any(overlap[0] > 0 for _, _, overlap in measured), "F06_OPTICAL_NO_DETECTED_OVERLAP")
    start, end = interval(obs["coarseStartBracketTick"]), interval(obs["coarseEndBracketTick"])
    require(start[0] < start[1] and end[0] < end[1], "F06_OPTICAL_COARSE_WINDOW")
    points = [x for outer, inner, _ in measured for x in (*outer, *inner)]
    outcomes = []
    for sa, sb in cells(start, points):
        for ea, eb in cells(end, points):
            polygon = clip([(sa, ea), (sb, ea), (sb, eb), (sa, eb)], 1, -1, 0)
            s_mid, e_mid = (sa+sb)/2, (ea+eb)/2
            for outer, inner, (min_time, max_time) in measured:
                if min_time > 0:
                    a, b, c = affine_overlap(s_mid, e_mid, outer)
                    polygon = clip(polygon, -a, -b, c - min_time)
                if polygon:
                    a, b, c = affine_overlap(s_mid, e_mid, inner)
                    polygon = clip(polygon, a, b, max_time - c)
                if not polygon:
                    break
            if polygon:
                outcomes.extend(polygon)
    require(bool(outcomes), "F06_OPTICAL_INCONSISTENT_PULSES")
    brackets = {}
    for j, name in enumerate(("start", "end")):
        values = [point[j] for point in outcomes]
        lower, upper = min(values), max(values)
        brackets[name] = [lower.numerator // lower.denominator, -(-upper.numerator // upper.denominator)]
    require(brackets["start"][1] - brackets["start"][0] <= whole(policy["maxEdgeWidthTick"]) and
            brackets["end"][1] - brackets["end"][0] <= whole(policy["maxEdgeWidthTick"]),
            "F06_OPTICAL_EDGE_AMBIGUITY")
    require(brackets["start"][1] < brackets["end"][0], "F06_OPTICAL_EDGE_ORDER")
    return {"schema": "BKL051_F06_OPTICAL_EDGE_INTERVAL_V1", "edgeBracketsTick": brackets,
            "source": "declared_optical_pulse_photometry", "frequencyHz": hz, "pulseCount": len(pulses),
            "policySha256": sha256(policy_raw).hexdigest(), "observationSha256": sha256(observation_raw).hexdigest(),
            "cameraFrameSha256": obs["cameraFrameSha256"], "photodiodeLogSha256": obs["photodiodeLogSha256"],
            "singleContiguousGateAssumed": True, "physicalSourcesAuthenticatedHere": False,
            "hardwareAcquiredHere": False, "admissionRequested": False}

if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: solve.py POLICY OBSERVATION REPORT")
    p, samples, report = map(Path, sys.argv[1:])
    result = solve(p.read_bytes(), samples.read_bytes())
    with report.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False), file=f)
