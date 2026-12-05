"""Verify declared calibrated trigger-out timing against the frozen F06 slots."""
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path

EDGE_SOURCE = "calibrated_qhy695a_trigger_out"
EDGE_ORIGINAL_PIN = "292b9d24c119a85281a7949f6569c40e423e6e7edc8b27485430228ee4d09dfe"
CAL_PIN = "0ef1e4c657fc01d3ab7608d5314faadcfdf4ae018c8f0465ac36f472962094d3"
ROSTER_PIN = "2aef6057de3920919efb55b785129359dfd6518a5b7473417cb9f76959cfa877"
BINDINGS = ("cameraIdentitySha256", "firmwareConfigurationSha256", "monitorConfigurationSha256")

def require(valid, code):
    if not valid:
        raise ValueError(code)

def sha(raw):
    return sha256(raw).hexdigest()

def packet_bytes(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()

def load(path, expected, *, edge_candidate=False):
    data = path.read_bytes()
    require(sha(data) == expected, "F06_TRIGGER_BRIDGE_CODE_PIN")
    if edge_candidate:
        # The exact validator receives a lab-only alternate expected source.
        # Neither the installed module nor its default physical source is changed.
        old = b'def __init__(self, record):'
        new = b'def __init__(self, record, *, expected_source=EDGE_SOURCE):'
        require(data.count(old) == 1, "F06_TRIGGER_BRIDGE_CLOCK_ENTRY")
        data = data.replace(old, new)
        old = b'record["edgeSource"] == EDGE_SOURCE'
        require(data.count(old) == 1, "F06_TRIGGER_BRIDGE_SOURCE_ENTRY")
        data = data.replace(old, b'record["edgeSource"] == expected_source')
        old = b'def validate(roster_raw, telemetry_raw, evidence_raw, *, tolerance_us, rate_error_ppm):'
        new = b'def validate(roster_raw, telemetry_raw, evidence_raw, *, tolerance_us, rate_error_ppm, expected_source=EDGE_SOURCE):'
        require(data.count(old) == 1, "F06_TRIGGER_BRIDGE_VERIFY_ENTRY")
        data = data.replace(old, new)
        old = b'clock = Clock(witness)'
        require(data.count(old) == 1, "F06_TRIGGER_BRIDGE_CLOCK_CALL")
        data = data.replace(old, b'clock = Clock(witness, expected_source=expected_source)')
    scope = {"__name__": "f06_trigger_bridge_dependency", "__file__": str(path)}
    exec(compile(data, str(path), "exec"), scope)
    return scope

def roster_rows(raw):
    require(sha(raw) == ROSTER_PIN, "F06_TRIGGER_BRIDGE_ROSTER_PIN")
    rows = list(csv.DictReader(StringIO(raw.decode("utf-8"))))
    require(len(rows) == 240, "F06_TRIGGER_BRIDGE_ROSTER_COUNT")
    return rows

def route(slot):
    if slot["connectionArm"] == "reconnect" and slot["frame"] == "1":
        return ("reconnect",)
    if slot["connectionArm"] == "reconnect" and slot["frame"] not in ("0", "1"):
        return ("reconnect", "remain_connected")
    return ("remain_connected",)

def correct(bracket, offsets, interval):
    start, end = interval(bracket)
    first, last = start + min(o[0] for o in offsets), end + max(o[1] for o in offsets)
    require(0 <= first <= last, "F06_TRIGGER_BRIDGE_NEGATIVE_REFERENCE")
    return [first, last]

def validate(base, roster_raw, telemetry_raw, trigger_raw, policy_raw, trials_raw, *,
             policy_pin, trials_pin, tolerance_us, rate_error_ppm):
    edge = load(base / "BKL051-F06-provenienza-temporale-posa-20261204/verifica-edge.py",
                EDGE_ORIGINAL_PIN, edge_candidate=True)
    cal = load(base / "BKL051-F06-QHY695A-qualifica-trigger-out-20261204/qualifica-trigger.py", CAL_PIN)
    require(sha(policy_raw) == policy_pin and sha(trials_raw) == trials_pin, "F06_TRIGGER_BRIDGE_CALIBRATION_PIN")
    c = cal["validate"](policy_raw, trials_raw)
    policy, acquisition, telemetry = map(edge["read_document"], (policy_raw, trigger_raw, telemetry_raw))
    require(acquisition["schema"] == "BKL051_F06_DECLARED_TRIGGER_EVIDENCE_V1" and
            acquisition["telemetrySha256"] == sha(telemetry_raw), "F06_TRIGGER_BRIDGE_TELEMETRY_PIN")
    require(acquisition["calibrationTrialsSha256"] == trials_pin and acquisition["calibrationPolicySha256"] == policy_pin,
            "F06_TRIGGER_BRIDGE_CALIBRATION_BINDING")
    for field in BINDINGS:
        require(acquisition[field] == policy[field], "F06_TRIGGER_BRIDGE_CONFIGURATION")
    require([x["session"] for x in acquisition["sessions"]] == [1, 2] and
            [x["session"] for x in telemetry] == [1, 2], "F06_TRIGGER_BRIDGE_SESSION")
    rows = roster_rows(roster_raw)
    groups = {(x["duration"], x["connection"]): x["correctionTicks"] for x in c["groups"]}
    outcome = {"schema": "BKL051_F06_DECLARED_PHYSICAL_EDGE_EVIDENCE_V1",
               "telemetrySha256": sha(telemetry_raw), "toleranceUs": acquisition["toleranceUs"], "sessions": []}
    kinds = {"remain": 0, "firstAfterReconnect": 0, "reconnectFollowingEnvelope": 0}
    for session, actual in zip(acquisition["sessions"], telemetry, strict=True):
        require(session["edgeSource"] == "qhy695a_trigger_out", "F06_TRIGGER_BRIDGE_SIGNAL")
        require(session["monitorFrequencyHz"] == c["counterHz"] and session["monitorCounterId"] == policy["captureCounterId"]
                and session["observedPolarity"] == policy["polarity"], "F06_TRIGGER_BRIDGE_MONITOR")
        require(actual["cameraIdentityAttestationSha256"] == policy["cameraIdentitySha256"],
                "F06_TRIGGER_BRIDGE_CAMERA_PIN")
        mapped = {k: v for k, v in session.items() if k != "frames"}
        mapped["edgeSource"] = EDGE_SOURCE
        mapped["frames"] = []
        session_roster = [r for r in rows if int(r["session"]) == session["session"]]
        blocks = actual["blocks"]
        flattened = [(b, i, f) for b in blocks for i, f in enumerate((b["prior"], *b["frames"]))]
        require(len(session_roster) == len(session["frames"]) == len(flattened) == 120,
                "F06_TRIGGER_BRIDGE_FRAME_COUNT")
        previous_end = None
        for slot, raw, (block, i, frame) in zip(session_roster, session["frames"], flattened, strict=True):
            require(raw["blockId"] == slot["blockId"] == block["id"] and
                    raw["frame"] == int(slot["frame"]) == i and
                    raw["blockSequence"] == int(slot["blockSequence"]) and
                    raw["connectionId"] == frame["connectionId"], "F06_TRIGGER_BRIDGE_SLOT")
            reconnect = slot["connectionArm"] == "reconnect"
            old, new = block["prior"]["connectionId"], block["frames"][0]["connectionId"]
            require((old != new) == reconnect and all(f["connectionId"] == new for f in block["frames"]),
                    "F06_TRIGGER_BRIDGE_RECONNECT")
            start = cal["interval"](raw["startTriggerBracket"])
            end = cal["interval"](raw["endTriggerBracket"])
            require((previous_end is None or previous_end < start[0]) and start[1] < end[0],
                    "F06_TRIGGER_BRIDGE_RAW_EDGE_ORDER")
            previous_end = end[1]
            branches = route(slot)
            kind = "reconnectFollowingEnvelope" if len(branches) > 1 else (
                "firstAfterReconnect" if branches[0] == "reconnect" else "remain")
            kinds[kind] += 1
            applicable = [groups[slot["durationLabel"], branch] for branch in branches]
            mapped["frames"].append({
                **{k: v for k, v in raw.items() if k not in ("startTriggerBracket", "endTriggerBracket")},
                "startMonitorBracket": correct(raw["startTriggerBracket"], [v["start"] for v in applicable], cal["interval"]),
                "endMonitorBracket": correct(raw["endTriggerBracket"], [v["end"] for v in applicable], cal["interval"]),
            })
        outcome["sessions"].append(mapped)
    result = edge["validate"](roster_raw, telemetry_raw, packet_bytes(outcome), tolerance_us=tolerance_us,
                              rate_error_ppm=rate_error_ppm, expected_source=EDGE_SOURCE)
    return {"schema": "BKL051_F06_CALIBRATED_TRIGGER_BRIDGE_LAB_V1", "checkedFrames": result["checkedFrames"],
            "frameTreatment": kinds, "clock": result, "source": EDGE_SOURCE,
            "predecessorCalibrationCodeSha256": CAL_PIN, "predecessorClockCodeSha256": EDGE_ORIGINAL_PIN,
            "calibrationPolicySha256": policy_pin, "calibrationTrialsSha256": trials_pin,
            "declaredTriggerSha256": sha(trigger_raw), "hardwareAuthenticated": False,
            "nativeAdmissionRequested": False, "scientificClosures": 0}
