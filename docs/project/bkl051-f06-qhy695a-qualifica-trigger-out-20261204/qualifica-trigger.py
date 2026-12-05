"""Calibrate declared QHY695A trigger-out edge intervals against an optical reference."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

PIN = re.compile(r"[0-9a-f]{64}")
GROUPS = tuple((d, c) for d in ("D1", "D2") for c in ("remain_connected", "reconnect"))
EDGES = ("start", "end")

def require(valid, code):
    if not valid:
        raise ValueError(code)

def digest(raw):
    return sha256(raw).hexdigest()

def distinct_fields(pairs):
    values = {}
    for key, value in pairs:
        require(key not in values, "F06_TRIGGER_DUPLICATE_FIELD")
        values[key] = value
    return values

def decode(raw):
    return json.loads(raw, object_pairs_hook=distinct_fields)

def whole(value):
    require(type(value) is int and value >= 0, "F06_TRIGGER_INTEGER")
    return value

def interval(values):
    require(type(values) is list and len(values) == 2, "F06_TRIGGER_INTERVAL")
    lo, hi = map(whole, values)
    require(lo <= hi, "F06_TRIGGER_INTERVAL")
    return lo, hi

def difference(a, b):
    return a[0] - b[1], a[1] - b[0]

def plus(a, b):
    return a[0] + b[0], a[1] + b[1]

def covers(outer, inner):
    return outer[0] <= inner[0] <= inner[1] <= outer[1]

def trial_offsets(trial, width):
    require(trial["referenceMethod"] == "independent_optical_integration_probe" and
            trial["signal"] == "qhy695a_trigger_out", "F06_TRIGGER_REFERENCE_SOURCE")
    measured = {channel: {edge: interval(trial[channel][edge]) for edge in EDGES}
                for channel in ("trigger", "optical")}
    for channel in measured.values():
        require(channel["start"][1] < channel["end"][0], "F06_TRIGGER_EDGE_ORDER")
        require(all(hi - lo <= width for lo, hi in channel.values()), "F06_TRIGGER_EDGE_WIDTH")
    return {edge: difference(measured["optical"][edge], measured["trigger"][edge]) for edge in EDGES}

def validate(policy_raw, trials_raw):
    policy, data = map(decode, (policy_raw, trials_raw))
    require(policy["schema"] == "BKL051_F06_TRIGGER_OUT_POLICY_V1" and
            data["schema"] == "BKL051_F06_TRIGGER_OUT_EDGE_TRIALS_V1", "F06_TRIGGER_SCHEMA")
    require(data["policySha256"] == digest(policy_raw), "F06_TRIGGER_POLICY_PIN")
    bindings = ("cameraIdentitySha256", "firmwareConfigurationSha256", "monitorConfigurationSha256")
    require(all(PIN.fullmatch(policy[k]) and data[k] == policy[k] for k in bindings), "F06_TRIGGER_CONFIGURATION")
    require(PIN.fullmatch(data["captureSourceSha256"]) and PIN.fullmatch(data["opticalSourceSha256"]) and
            data["captureSourceSha256"] != data["opticalSourceSha256"], "F06_TRIGGER_ORIGINAL_PINS")
    require(data["captureCounterId"] == policy["captureCounterId"]
            and data["opticalCounterId"] == policy["captureCounterId"], "F06_TRIGGER_COUNTER_DOMAIN")
    hz = whole(policy["captureCounterHz"])
    require(hz > 0 and data["counterHz"] == hz, "F06_TRIGGER_COUNTER_RATE")
    polarity = policy["polarity"]
    require(polarity in ("active_high", "active_low") and data["observedPolarity"] == polarity,
            "F06_TRIGGER_POLARITY")
    width, guard, max_offset_width = map(whole, (policy["inputEdgeMaxWidthTicks"],
                                                  policy["holdoutGuardTicks"],
                                                  policy["maxCorrectionWidthTicks"]))
    minimum = whole(policy["minimumTrialsPerSplitAndGroup"])
    require(minimum >= 2 and max_offset_width > 0, "F06_TRIGGER_CALIBRATION_POLICY")
    for trial in data["trials"]:
        require((trial["duration"], trial["connection"]) in GROUPS and trial["split"] in ("calibration", "verification"),
                "F06_TRIGGER_TRIAL_GROUP")
    ids = [row["trialId"] for row in data["trials"]]
    require(all(isinstance(i, str) and i.strip() for i in ids) and len(ids) == len(set(ids)),
            "F06_TRIGGER_TRIAL_REUSE")
    event_span = sorted((interval(row["trigger"]["start"])[0], interval(row["trigger"]["end"])[1])
                        for row in data["trials"])
    require(all(end < next_start for (_, end), (next_start, _) in zip(event_span, event_span[1:])),
            "F06_TRIGGER_REUSED_EDGE_INTERVAL")
    by_group = []
    for group in GROUPS:
        selected = [r for r in data["trials"] if (r["duration"], r["connection"]) == group]
        train = [r for r in selected if r["split"] == "calibration"]
        test = [r for r in selected if r["split"] == "verification"]
        require(min(len(train), len(test)) >= minimum, "F06_TRIGGER_TOO_FEW_INDEPENDENT_TRIALS")
        reference = [trial_offsets(r, width) for r in train]
        bounds = {edge: (min(x[edge][0] for x in reference) - guard,
                         max(x[edge][1] for x in reference) + guard) for edge in EDGES}
        require(all(hi - lo <= max_offset_width for lo, hi in bounds.values()),
                "F06_TRIGGER_CORRECTION_TOO_UNCERTAIN")
        for r in test:
            observed = trial_offsets(r, width)
            require(all(covers(bounds[edge], observed[edge]) for edge in EDGES),
                    "F06_TRIGGER_HOLDOUT_OUTSIDE_CORRECTION")
            for edge in EDGES:
                candidate = plus(interval(r["trigger"][edge]), bounds[edge])
                require(covers(candidate, interval(r["optical"][edge])), "F06_TRIGGER_HOLDOUT_EDGE_COVERAGE")
        by_group.append({"duration": group[0], "connection": group[1], "calibrationTrials": len(train),
                         "verificationTrials": len(test), "correctionTicks": bounds})
    return {"schema": "BKL051_F06_TRIGGER_OUT_CALIBRATION_CHECK_V1", "groups": by_group,
            "counterHz": hz, "policySha256": digest(policy_raw), "trialsSha256": digest(trials_raw),
            "declaredCalibrationConsistent": True, "rawOpticalOriginAuthenticated": False,
            "hardwareAttestedHere": False, "admissionRequested": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("policy", "trials", "report"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    output = validate(args.policy.read_bytes(), args.trials.read_bytes())
    with args.report.open("x", encoding="utf-8", newline="\n") as f:
        print(json.dumps(output, indent=2, sort_keys=True, allow_nan=False), file=f)
