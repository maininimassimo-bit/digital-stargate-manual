"""Challenge the trigger-out calibration using synthetic counter intervals."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys

module, output = map(Path, sys.argv[1:])
spec = importlib.util.spec_from_file_location("checker", module)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
def raw(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()

keys = ("cameraIdentitySha256", "firmwareConfigurationSha256", "monitorConfigurationSha256")
pins = {k: checker.digest(("fixture " + k).encode()) for k in keys}
policy = {"schema": "BKL051_F06_TRIGGER_OUT_POLICY_V1", **pins, "captureCounterId": "fixture-pps",
          "captureCounterHz": 1_000_000, "polarity": "active_high", "inputEdgeMaxWidthTicks": 16,
          "holdoutGuardTicks": 10, "maxCorrectionWidthTicks": 100, "minimumTrialsPerSplitAndGroup": 3}
trials = []
for g, (duration, connection) in enumerate(checker.GROUPS, 1):
    for i, jitter in enumerate((-3, 5, 0, 0, 1, -2)):
        t = 5000 + 500000 * (g * 6 + i)
        end = t + (125000 if duration == "D1" else 360000)
        delta_start, delta_end = 17 + 3*g + jitter, -10 - 2*g + jitter
        trials.append({"trialId": f"{g}/{i}", "split": "calibration" if i < 3 else "verification",
                       "duration": duration, "connection": connection,
                       "referenceMethod": "independent_optical_integration_probe", "signal": "qhy695a_trigger_out",
                       "trigger": {"start": [t-2, t+3], "end": [end-3, end+4]},
                       "optical": {"start": [t+delta_start-4, t+delta_start+4],
                                   "end": [end+delta_end-3, end+delta_end+4]}})
doc = {"schema": "BKL051_F06_TRIGGER_OUT_EDGE_TRIALS_V1", **pins, "captureCounterId": "fixture-pps",
       "opticalCounterId": "fixture-pps", "counterHz": 1_000_000, "observedPolarity": "active_high",
       "captureSourceSha256": checker.digest(b"fixture trigger recorder"),
       "opticalSourceSha256": checker.digest(b"fixture optical recorder"),
       "policySha256": checker.digest(raw(policy)), "trials": trials}
base = checker.validate(raw(policy), raw(doc))

refusals = []
def refuse(name, expected, mutate):
    item = deepcopy(doc)
    mutate(item)
    try:
        checker.validate(raw(policy), raw(item))
    except ValueError as exc:
        if str(exc) != expected:
            raise AssertionError(f"{name}: expected {expected}, got {exc}") from exc
    else:
        raise AssertionError(f"Unexpected acceptance for {name}")
    refusals.append({"case": name, "error": expected})

refuse("ASCOM property is not optical evidence", "F06_TRIGGER_REFERENCE_SOURCE",
       lambda d: d["trials"][0].update(referenceMethod="ASCOM.LastExposureStartTime"))
refuse("other timestamp domain", "F06_TRIGGER_COUNTER_DOMAIN",
       lambda d: d.update(opticalCounterId="other-counter"))
refuse("wrong polarity", "F06_TRIGGER_POLARITY",
       lambda d: d.update(observedPolarity="active_low"))
refuse("wrong firmware", "F06_TRIGGER_CONFIGURATION",
       lambda d: d.update(firmwareConfigurationSha256="1"*64))
refuse("reused training trial as holdout", "F06_TRIGGER_TRIAL_REUSE",
       lambda d: d["trials"][3].update(trialId=d["trials"][0]["trialId"]))
refuse("held-out latency changed", "F06_TRIGGER_HOLDOUT_OUTSIDE_CORRECTION",
       lambda d: d["trials"][3]["optical"].update(start=[x+200 for x in d["trials"][3]["optical"]["start"]]))
refuse("optical estimate too broad", "F06_TRIGGER_EDGE_WIDTH",
       lambda d: d["trials"][3]["optical"]["start"].__setitem__(1, d["trials"][3]["optical"]["start"][1]+30))
refuse("unstable calibration group", "F06_TRIGGER_CORRECTION_TOO_UNCERTAIN",
       lambda d: d["trials"][2]["optical"].update(start=[x+200 for x in d["trials"][2]["optical"]["start"]]))
refuse("missing independent validation group", "F06_TRIGGER_TOO_FEW_INDEPENDENT_TRIALS",
       lambda d: d["trials"].pop(3))
refuse("detached signed policy digest", "F06_TRIGGER_POLICY_PIN",
       lambda d: d.update(policySha256="0"*64))
refuse("same trigger interval under a second trial ID", "F06_TRIGGER_REUSED_EDGE_INTERVAL",
       lambda d: d["trials"][3].update(trigger=deepcopy(d["trials"][0]["trigger"])))
report = {"schema": "BKL051_F06_TRIGGER_OUT_SYNTHETIC_QUALIFICATION_V1",
          "result": base, "refusals": refusals, "trials": len(trials), "synthetic": True,
          "cameraConnected": False, "physicalCalibrationVerified": False, "pixInsightStarted": False,
          "nativeAdmissionRequested": False, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)
