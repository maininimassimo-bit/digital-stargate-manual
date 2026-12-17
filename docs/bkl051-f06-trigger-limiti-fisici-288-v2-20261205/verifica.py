"""Check exposure and pause limits on the calibrated Trigger Out intervals."""
import argparse
import csv
from fractions import Fraction
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
COMBINED = ("BKL051-F06-trigger-originali-288-20261205/verifica.py",
            "b733353f52e441f630ae69912b9ae8aabc37965838c471f148f82b1c9bb8b8b5")
LIMITS = ("BKL051-F06-catena-acquisizione-288-20261205/verifica.py",
          "f5e8566d3b900868bf9c9f20b1599337aad3bdc5a878ebc9d1550ff4097fc91f")


def digest(raw):
    return sha256(raw).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def load(relative, pin):
    path = ROOT / relative
    raw = path.read_bytes()
    need(digest(raw) == pin, "F06_TRIGGER_LIMIT_CODE_PIN")
    scope = {"__file__": str(path), "__name__": "f06_trigger_limits_dependency"}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def check_calibration_durations(trials, plan):
    durations = {label: Fraction(str(value)) for label, value in plan["durationsMs"].items()}
    tolerance = Fraction(str(plan["settings"]["exposureToleranceMs"]))
    tick_ms = Fraction(1000, trials["counterHz"])
    count = 0
    for row in trials["trials"]:
        nominal = durations[row["duration"]]
        start, end = row["optical"]["start"], row["optical"]["end"]
        lower, upper = (end[0] - start[1]) * tick_ms, (end[1] - start[0]) * tick_ms
        need(nominal - tolerance <= lower <= upper <= nominal + tolerance,
             "F06_TRIGGER_LIMIT_CALIBRATION_DURATION")
        count += 1
    return count


def validate_limits(combined, readback, raw_inputs, observed, plan, options):
    roster, telemetry, trigger, policy, trials = raw_inputs
    bridge = readback["bridge"]()
    previous = bridge["validate_calibrated"]
    limits = load(*LIMITS)
    applied = []

    def validate_then_check(edge, roster_bytes, telemetry_bytes, corrected, *, expected_source, **settings):
        checked = previous(edge, roster_bytes, telemetry_bytes, corrected,
                           expected_source=expected_source, **settings)
        need(not applied and expected_source == "calibrated_qhy695a_trigger_out"
             and checked["evidenceSha256"] == digest(corrected)
             and checked["telemetrySha256"] == digest(telemetry_bytes)
             and checked["rosterSha256"] == digest(roster_bytes),
             "F06_TRIGGER_LIMIT_CORRECTED_SOURCE")
        typed = dict(edge, Clock=lambda record: edge["Clock"](record, expected_source=expected_source))
        rows = list(csv.DictReader(StringIO(roster_bytes.decode("utf-8"))))
        report = limits["pause_check"](rows, plan, readback["read_document"](telemetry_bytes),
                                       readback["read_document"](corrected), typed)
        applied.append((digest(corrected), report))
        return checked

    bridge["validate_calibrated"] = validate_then_check
    timing = bridge["validate"](combined["ROOT"], roster, telemetry, trigger, policy, trials,
                                **{key: options[key] for key in ("policy_pin", "trials_pin",
                                    "tolerance_us", "rate_error_ppm")})
    need(len(applied) == 1 and timing["checkedFrames"] == observed["checkedRawTriggerEvents"] == 288
         and timing["declaredTriggerSha256"] == observed["triggerSha256"] == digest(trigger)
         and timing["clock"]["telemetrySha256"] == observed["telemetrySha256"] == digest(telemetry)
         and timing["clock"]["rosterSha256"] == observed["rosterSha256"] == digest(roster),
         "F06_TRIGGER_LIMIT_INPUT_JOIN")
    corrected_pin, report = applied[0]
    report["checkedCalibrationOpticalDurations"] = check_calibration_durations(readback["read_document"](trials), plan)
    return {"correctedEdgeEvidenceSha256": corrected_pin, "checkedPhysicalDurations": 288, **report}


def run(roster, plan, telemetry, trigger, policy, trials, export_one, export_two,
        originals, sources, **options):
    paths = (roster, plan, telemetry, trigger, policy, trials, export_one, export_two)
    snapshot = tuple(path.read_bytes() for path in paths)
    combined = load(*COMBINED)
    readback = combined["load"](combined["TRIGGER"], combined["TRIGGER_PIN"])
    observed = combined["run"](*paths, originals, sources, **options)
    need(observed["planSha256"] == digest(snapshot[1]), "F06_TRIGGER_LIMIT_PLAN_PIN")
    physical = validate_limits(combined, readback, (snapshot[0], *snapshot[2:6]), observed,
                               readback["read_document"](snapshot[1]), options)
    need(tuple(path.read_bytes() for path in paths) == snapshot, "F06_TRIGGER_LIMIT_INPUT_CHANGED")
    return {"schema": "BKL051_F06_TRIGGER_PHYSICAL_LIMITS_REVIEW_288_V1",
            "evidence": observed, **physical, "productionQualified": False, "admissionRequested": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    names = ("roster", "plan", "telemetry", "trigger", "policy", "trials",
             "export_one", "export_two", "originals", "sources")
    for name in (*names, "output"):
        parser.add_argument(name, type=Path)
    for name in ("config-pin", "policy-pin", "trials-pin"):
        parser.add_argument(f"--{name}", required=True)
    for name in ("tolerance-us", "rate-error-ppm"):
        parser.add_argument(f"--{name}", required=True, type=int)
    args = vars(parser.parse_args())
    paths = [args.pop(name) for name in names]
    output = args.pop("output")
    result = run(*paths, **args)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False), file=stream)
