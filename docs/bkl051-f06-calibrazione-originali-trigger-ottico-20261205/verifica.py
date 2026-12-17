"""Reconcile raw QHY and optical calibration exports before F06 acceptance checks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
LIMITS = ROOT / "BKL051-F06-trigger-limiti-fisici-288-v2-20261205/verifica.py"
LIMITS_PIN = "078286c83abcba3ae49e7e700f9ac23dfb23b4013b9f45721916a83e3e30d4ba"
SCHEMA = "BKL051_F06_CALIBRATION_RECORDER_EXPORT_REVIEW_V1"
FIELDS = ("trialId", "split", "duration", "connection")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def read_document(raw):
    def unique(pairs):
        values = dict(pairs)
        need(len(values) == len(pairs), "F06_CAL_EXPORT_DUPLICATE_KEY")
        return values

    def unexpected(_):
        raise ValueError("F06_CAL_EXPORT_JSON")

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=unexpected)


def serialized(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False)


def pin_format(value):
    return type(value) is str and len(value) == 64 and all(char in "0123456789abcdef" for char in value)


def reconcile(document, capture_raw, optical_raw, *, trigger_config_pin, optical_config_pin):
    need(pin_format(trigger_config_pin) and pin_format(optical_config_pin), "F06_CAL_EXPORT_CONFIGURATION")
    need(document["monitorConfigurationSha256"] == trigger_config_pin and trigger_config_pin != optical_config_pin,
         "F06_CAL_EXPORT_CONFIGURATION")
    fingerprints = (digest(capture_raw), digest(optical_raw))
    need(fingerprints == (document["captureSourceSha256"], document["opticalSourceSha256"])
         and fingerprints[0] != fingerprints[1], "F06_CAL_EXPORT_BYTES")
    declarations = document["trials"]
    need(type(declarations) is list and declarations, "F06_CAL_EXPORT_TRIALS")
    results = []
    for channel, raw, configuration, counter_key, source in (
            ("trigger", capture_raw, trigger_config_pin, "captureCounterId", "qhy695a_trigger_out"),
            ("optical", optical_raw, optical_config_pin, "opticalCounterId", "independent_optical_integration_probe")):
        export = read_document(raw)
        expected = {"schema": SCHEMA, "source": source, "configurationSha256": configuration,
                    "counterId": document[counter_key], "counterHz": document["counterHz"]}
        need(type(export) is dict and set(export) == {*expected, "trials"} and
             serialized({key: export[key] for key in expected}) == serialized(expected),
             "F06_CAL_EXPORT_HEADER")
        need(type(export["trials"]) is list and len(export["trials"]) == len(declarations),
             "F06_CAL_EXPORT_COUNT")
        for captured, trial in zip(export["trials"], declarations, strict=True):
            expected_trial = {**{field: trial[field] for field in FIELDS}, "brackets": trial[channel]}
            need(serialized(captured) == serialized(expected_trial), "F06_CAL_EXPORT_TRIAL_MISMATCH")
        results.append({"channel": channel, "trials": len(declarations), "sourceSha256": digest(raw)})
    return results


def limits():
    raw = LIMITS.read_bytes()
    need(digest(raw) == LIMITS_PIN, "F06_CAL_EXPORT_LIMITS_PIN")
    scope = {"__file__": str(LIMITS), "__name__": "f06_cal_export_dependency"}
    exec(compile(raw, str(LIMITS), "exec"), scope)
    return scope


def run(roster, plan, telemetry, trigger, policy, trials, export_one, export_two,
        originals, sources, capture, optical, *, optical_config_pin, **parameters):
    paths = (roster, plan, telemetry, trigger, policy, trials, export_one, export_two, capture, optical)
    snapshot = tuple(path.read_bytes() for path in paths)
    trials_bytes, capture_raw, optical_raw = snapshot[5], snapshot[-2], snapshot[-1]
    need(digest(trials_bytes) == parameters["trials_pin"], "F06_CAL_EXPORT_TRIALS_PIN")
    evidence = reconcile(read_document(trials_bytes), capture_raw, optical_raw,
                         trigger_config_pin=parameters["config_pin"], optical_config_pin=optical_config_pin)
    before = limits()["run"](*paths[:-2], originals, sources, **parameters)
    need(all(row["trials"] == before["checkedCalibrationOpticalDurations"] for row in evidence),
         "F06_CAL_EXPORT_CALIBRATION_JOIN")
    other_sources = {row["sha256"] for row in before["evidence"]["sourceRecords"]}
    other_sources.update(row["recorderExportSha256"] for row in before["evidence"]["recorderExports"])
    need(not other_sources.intersection((digest(capture_raw), digest(optical_raw))), "F06_CAL_EXPORT_SOURCE_ALIAS")
    need(tuple(path.read_bytes() for path in paths) == snapshot, "F06_CAL_EXPORT_INPUT_CHANGED")
    return {"schema": "BKL051_F06_CALIBRATION_EXPORTS_REVIEW_RESULT_V1", "result": before,
            "calibrationSources": evidence, "calibrationTrialsSha256": digest(trials_bytes),
            "opticalConfigurationSha256": optical_config_pin, "externalProvenanceAuthenticated": False,
            "productionQualified": False, "admissionRequested": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    names = ("roster", "plan", "telemetry", "trigger", "policy", "trials", "export_one", "export_two",
             "originals", "sources", "capture", "optical")
    for name in (*names, "output"):
        parser.add_argument(name, type=Path)
    for name in ("config-pin", "policy-pin", "trials-pin", "optical-config-pin"):
        parser.add_argument(f"--{name}", required=True)
    for name in ("tolerance-us", "rate-error-ppm"):
        parser.add_argument(f"--{name}", required=True, type=int)
    args = vars(parser.parse_args())
    paths = [args.pop(name) for name in names]
    output = args.pop("output")
    result = run(*paths, **args)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False), file=stream)
