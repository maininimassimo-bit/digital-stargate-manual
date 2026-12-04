"""Exercise optical edge identifiability on partial, full and absent pulse signals."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

module_path, output = map(Path, sys.argv[1:])
spec = importlib.util.spec_from_file_location("optical", module_path)
optical = importlib.util.module_from_spec(spec)
spec.loader.exec_module(optical)

def packet(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()

def label(name):
    return sha256(("fixture " + name).encode()).hexdigest()

policy = {"schema": "BKL051_F06_OPTICAL_PULSE_POLICY_V1", "integrationModel": "single_contiguous_gate",
          "counterId": "fixture-pulse-counter", "frequencyHz": 1000000, "patchCalibrationSha256": label("patch"),
          "maxEdgeWidthTick": 30}
starts = [100, 215, 415, 575, 800, 990, 1170, 1300]
pulse_width = 85
cases = [(250, 1030), (261, 1205), (437, 1024)]
successes = []
for number, (a, b) in enumerate(cases, 1):
    obs = {"schema": "BKL051_F06_OPTICAL_PULSE_FRAME_V1", "counterId": policy["counterId"],
           "frequencyHz": policy["frequencyHz"], "patchCalibrationSha256": policy["patchCalibrationSha256"],
           "cameraFrameSha256": label(f"image {number}"), "photodiodeLogSha256": label(f"diode {number}"),
           "patchFluxRecordSha256": label(f"patch flux {number}"), "policySha256": sha256(packet(policy)).hexdigest(),
           "coarseStartBracketTick": [150, 500], "coarseEndBracketTick": [900, 1400], "pulses": []}
    for i, t in enumerate(starts):
        end = t + pulse_width
        overlap = max(0, min(b, end) - max(a, t))
        observed_signal = overlap * 20
        obs["pulses"].append({"id": f"pulse-{i}", "patchId": f"patch-{i}", "startTick": [t-1,t+1],
                              "endTick": [end-1,end+1], "backgroundSubtractedSignal": [
                                  max(0, observed_signal - 6), observed_signal + 6
                              ], "signalPerTick": [19,21],
                              "photometryStatus": "linear_unsaturated_calibrated",
                              "responseModel": "bounded_constant_rate_independent_patch"})
    result = optical.solve(packet(policy), packet(obs))
    bound = result["edgeBracketsTick"]
    assert bound["start"][0] <= a <= bound["start"][1] < bound["end"][0] <= b <= bound["end"][1]
    # Independent integer-grid oracle for the same necessary inequalities.
    # This checks all integer gates in the broad windows without using polygon code.
    constraints = [(p["startTick"][0], p["startTick"][1], p["endTick"][0], p["endTick"][1],
                    *p["backgroundSubtractedSignal"], *p["signalPerTick"]) for p in obs["pulses"]]
    accepted = []
    ss, se = obs["coarseStartBracketTick"]
    es, ee = obs["coarseEndBracketTick"]
    for start in range(ss, se + 1):
        for end in range(es, ee + 1):
            if all(max(0, min(end, oh) - max(start, ol)) * high_rate >= low_signal and
                   max(0, min(end, ih) - max(start, il)) * low_rate <= high_signal
                   for ol, il, ih, oh, low_signal, high_signal, low_rate, high_rate in constraints):
                accepted.append((start, end))
    assert accepted and min(x[0] for x in accepted) >= bound["start"][0]
    assert max(x[0] for x in accepted) <= bound["start"][1]
    assert min(x[1] for x in accepted) >= bound["end"][0]
    assert max(x[1] for x in accepted) <= bound["end"][1]
    successes.append({"case": number, "trueGateTicks": [a,b], "verified": result,
                      "integerOracleCandidateCount": len(accepted),
                      "integerOracleAllCandidatesEnclosed": True})
    if number == 1:
        reference = obs
negatives = []
def refuse(name, expected, mutate):
    changed = deepcopy(reference)
    mutate(changed)
    try:
        optical.solve(packet(policy), packet(changed))
    except ValueError as exc:
        if str(exc) != expected:
            raise AssertionError(f"{name}: expected {expected}, got {exc}") from exc
    else:
        raise AssertionError(f"Unexpected acceptance for {name}")
    negatives.append({"case": name, "error": expected})

refuse("uncalibrated saturation", "F06_OPTICAL_PHOTOMETRY_STATE",
       lambda d: d["pulses"][1].update(photometryStatus="saturated"))
refuse("same patch assigned to different pulse", "F06_OPTICAL_PATCH_REUSE",
       lambda d: d["pulses"][1].update(patchId=d["pulses"][0]["patchId"]))
refuse("wrong photodiode counter", "F06_OPTICAL_SCOPE", lambda d: d.update(counterId="other"))
refuse("policy changed", "F06_OPTICAL_POLICY_PIN", lambda d: d.update(policySha256="0"*64))
refuse("signal exceeds possible pulse overlap", "F06_OPTICAL_INCONSISTENT_PULSES",
       lambda d: d["pulses"][1].update(backgroundSubtractedSignal=[2000,2100]))
refuse("unobserved border pulses leave ambiguous exposure", "F06_OPTICAL_EDGE_AMBIGUITY",
       lambda d: d.update(pulses=[p for i,p in enumerate(d["pulses"]) if i not in (1,5)]))
refuse("no pulse above detection bound", "F06_OPTICAL_NO_DETECTED_OVERLAP",
       lambda d: [p.update(backgroundSubtractedSignal=[0,5]) for p in d["pulses"]])
refuse("pulse calibration claims zero lower illumination", "F06_OPTICAL_RATE",
       lambda d: d["pulses"][2].update(signalPerTick=[0,21]))
report = {"schema": "BKL051_F06_OPTICAL_EDGE_INTERVAL_SYNTHETIC_TEST_V1", "synthetic": True,
          "successes": successes, "refusals": negatives, "hardwareAcquired": False, "pixInsightStarted": False,
          "nativeAdmissionRequested": False, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=out)
