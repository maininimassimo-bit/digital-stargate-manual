"""Compare the declared QHY triggers with the original proposed recorder export."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
BRIDGE = ROOT / "BKL051-F06-trigger-out-288-20261205/verifica.py"
BRIDGE_PIN = "8875de468bf1a4f8841a1030cdc569984cd7e84ea51ebf99047a0ffc2b7b420f"
SCHEMA = "BKL051_F06_TRIGGER_RECORDER_EXPORT_REVIEW_V1"
METADATA = ("session", "edgeSource", "monitorCounterId", "monitorFrequencyHz",
            "observedPolarity", "anchors")
EVENT = ("reviewOrder", "slotOrigin", "canonicalBlockSequence", "blockId", "frame",
         "connectionId", "originalName", "originalSha256", "startTriggerBracket", "endTriggerBracket")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read_document(raw):
    def unique(pairs):
        result = dict(pairs)
        need(len(result) == len(pairs), "F06_TRIGGER_EXPORT_DUPLICATE_KEY")
        return result

    def invalid(_):
        raise ValueError("F06_TRIGGER_EXPORT_JSON")

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid)


def canonical(record):
    return json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False)


def match_projection(declared, captured, fields, mismatch):
    need(type(captured) is dict and set(captured) == set(fields), mismatch)
    need(all(field in declared for field in fields), mismatch)
    need(canonical(captured) == canonical({field: declared[field] for field in fields}), mismatch)


def reconcile(trigger, exports, *, configuration_pin):
    need(len(exports) == 2 and len(trigger["sessions"]) == 2, "F06_TRIGGER_EXPORT_SESSION_COUNT")
    need(type(configuration_pin) is str and len(configuration_pin) == 64
         and all(char in "0123456789abcdef" for char in configuration_pin)
         and trigger["monitorConfigurationSha256"] == configuration_pin, "F06_TRIGGER_EXPORT_CONFIGURATION")
    report = []
    for expected, declared, raw in zip((1, 2), trigger["sessions"], exports, strict=True):
        need(type(declared["session"]) is int and declared["session"] == expected, "F06_TRIGGER_EXPORT_SESSION")
        fingerprint = digest(raw)
        need(fingerprint == declared["monitorOriginalSha256"], "F06_TRIGGER_EXPORT_HASH")
        captured = read_document(raw)
        need(type(captured) is dict and set(captured) == {"schema", "configurationSha256", "metadata", "events"}
             and captured["schema"] == SCHEMA, "F06_TRIGGER_EXPORT_SCHEMA")
        need(captured["configurationSha256"] == configuration_pin, "F06_TRIGGER_EXPORT_CONFIGURATION")
        match_projection(declared, captured["metadata"], METADATA, "F06_TRIGGER_EXPORT_METADATA")
        need(type(captured["events"]) is list and len(captured["events"]) == len(declared["frames"]) == 144,
             "F06_TRIGGER_EXPORT_EVENT_COUNT")
        for frame, captured_frame in zip(declared["frames"], captured["events"], strict=True):
            match_projection(frame, captured_frame, EVENT, "F06_TRIGGER_EXPORT_EVENT")
        report.append({"session": expected, "matchedRawTriggerEvents": 144, "recorderExportSha256": fingerprint})
    need(report[0]["recorderExportSha256"] != report[1]["recorderExportSha256"], "F06_TRIGGER_EXPORT_REUSED")
    return report


def bridge():
    raw = BRIDGE.read_bytes()
    need(digest(raw) == BRIDGE_PIN, "F06_TRIGGER_EXPORT_BRIDGE_PIN")
    scope = {"__file__": str(BRIDGE), "__name__": "f06_trigger_bridge"}
    exec(compile(raw, str(BRIDGE), "exec"), scope)
    return scope["build"]()


def run(paths, *, config_pin, policy_pin, trials_pin, tolerance_us, rate_error_ppm):
    snapshots = tuple(path.read_bytes() for path in paths)
    roster, telemetry, trigger, policy, trials, export_one, export_two = snapshots
    matched = reconcile(read_document(trigger), (export_one, export_two), configuration_pin=config_pin)
    timing = bridge()["validate"](ROOT, roster, telemetry, trigger, policy, trials, policy_pin=policy_pin,
                                  trials_pin=trials_pin, tolerance_us=tolerance_us, rate_error_ppm=rate_error_ppm)
    need(timing["checkedFrames"] == sum(row["matchedRawTriggerEvents"] for row in matched),
         "F06_TRIGGER_EXPORT_TIMING_COUNT")
    need(tuple(path.read_bytes() for path in paths) == snapshots, "F06_TRIGGER_EXPORT_INPUT_CHANGED")
    return {"schema": "BKL051_F06_TRIGGER_RECORDER_READBACK_REVIEW_V1", "sessions": matched,
            "calibratedTiming": timing, "recorderAuthenticated": False,
            "productionQualified": False, "admissionRequested": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("roster", "telemetry", "trigger", "policy", "trials", "export_one", "export_two", "output"):
        parser.add_argument(name, type=Path)
    for name in ("config-pin", "policy-pin", "trials-pin"):
        parser.add_argument(f"--{name}", required=True)
    for name in ("tolerance-us", "rate-error-ppm"):
        parser.add_argument(f"--{name}", required=True, type=int)
    args = vars(parser.parse_args())
    output = args.pop("output")
    paths = [args.pop(name) for name in ("roster", "telemetry", "trigger", "policy", "trials", "export_one", "export_two")]
    result = run(paths, **args)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False), file=stream)
