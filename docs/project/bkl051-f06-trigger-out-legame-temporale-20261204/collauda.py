"""Prove the calibrated timing bridge against the existing independent synthetic controls."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys

base, tool_path, output = map(Path, sys.argv[1:])
spec = importlib.util.spec_from_file_location("bridge", tool_path)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)

def prior_fixture(path, pin, marker, env):
    raw = path.read_bytes()
    assert bridge.sha(raw) == pin
    code, sep, _ = raw.partition(marker)
    assert sep
    exec(compile(code, str(path), "exec"), env)
    return env

roster_path = base / "BKL051-F06-fascicolo-acquisizione-695A-M-20261204/sequenza-240-pose.csv"
clock_path = base / "BKL051-F06-provenienza-temporale-posa-20261204/verifica-edge.py"
clock_fixture = clock_path.with_name("collauda.py")
clock_pin = "8782a560c0ce97414aa823c2ad8feef2f2f4eec552750352343cd069de6b93d2"
old_arg = sys.argv
try:
    sys.argv = [str(clock_fixture), str(clock_path), str(roster_path), str(output)]
    clock = prior_fixture(clock_fixture, clock_pin, b"\ngood = tool.validate(", {})
    trigger_fixture = base / "BKL051-F06-QHY695A-qualifica-trigger-out-20261204/collauda.py"
    cal_path = trigger_fixture.with_name("qualifica-trigger.py")
    sys.argv = [str(trigger_fixture), str(cal_path), str(output)]
    cal = prior_fixture(trigger_fixture, "3b6c76d2a8bfd115d70e8d6b74bd9ceb64716b40bc519a548335829b69ca4541",
                        b"\nbase = checker.validate(", {})
finally:
    sys.argv = old_arg
# The two independent fixture generators intentionally use separate representations.
# Only this adapter binds their declared identities and models the reversible signal offsets.
policy_raw, trials_raw = cal["raw"](cal["policy"]), cal["raw"](cal["doc"])
pinned = {"policy_pin": bridge.sha(policy_raw), "trials_pin": bridge.sha(trials_raw),
          "tolerance_us": 1000, "rate_error_ppm": 4}
policy = cal["policy"]
calibration = cal["checker"].validate(policy_raw, trials_raw)
corrections = {(row["duration"], row["connection"]): row["correctionTicks"] for row in calibration["groups"]}
telemetry = deepcopy(clock["sessions"])
witness = deepcopy(clock["evidence"])
witness["schema"] = "BKL051_F06_DECLARED_TRIGGER_EVIDENCE_V1"
witness["calibrationPolicySha256"], witness["calibrationTrialsSha256"] = pinned["policy_pin"], pinned["trials_pin"]
witness.update({k: policy[k] for k in bridge.BINDINGS})
for j, (session, evidence) in enumerate(zip(telemetry, witness["sessions"], strict=True)):
    session["cameraIdentityAttestationSha256"] = policy["cameraIdentitySha256"]
    evidence.update(edgeSource="qhy695a_trigger_out", observedPolarity=policy["polarity"],
                    monitorCounterId=policy["captureCounterId"])
    frames = [(b, i, f) for b in session["blocks"] for i, f in enumerate((b["prior"], *b["frames"]))]
    rows = [r for r in clock["roster"] if int(r["session"]) == evidence["session"]]
    connection_id = f"fixture-{j}-0"
    for slot, trigger, (block, i, frame) in zip(rows, evidence["frames"], frames, strict=True):
        if i == 1 and slot["connectionArm"] == "reconnect":
            connection_id = f"fixture-{j}-{slot['blockSequence']}"
        frame["connectionId"] = trigger["connectionId"] = connection_id
        for name in ("start", "end"):
            arm = bridge.route(slot)[0]
            lo, hi = corrections[slot["durationLabel"], arm][name]
            center = (lo + hi) // 2
            trigger[f"{name}TriggerBracket"] = [t - center for t in trigger.pop(f"{name}MonitorBracket")]

def verify(candidate, *, mutations=None, settings=None):
    original = deepcopy(telemetry)
    item = deepcopy(candidate)
    if mutations:
        mutations(original, item)
    telemetry_raw = bridge.packet_bytes(original)
    if not mutations or item.pop("bindUpdatedTelemetry", True):
        item["telemetrySha256"] = bridge.sha(telemetry_raw)
    return bridge.validate(base, roster_path.read_bytes(), telemetry_raw, bridge.packet_bytes(item),
                           policy_raw, trials_raw, **(pinned | (settings or {})))

result = verify(witness)
assert result["checkedFrames"] == 240
assert result["frameTreatment"] == {"remain": 220, "firstAfterReconnect": 4, "reconnectFollowingEnvelope": 16}
negative = []
def refuse(label, code, mutate=None, settings=None):
    try:
        verify(witness, mutations=mutate, settings=settings)
    except ValueError as exc:
        if str(exc) != code:
            raise AssertionError(f"{label}: expected {code}, got {exc}") from exc
    else:
        raise AssertionError(label)
    negative.append({"case": label, "error": code})
refuse("caller-supplied wrong calibration pin", "F06_TRIGGER_BRIDGE_CALIBRATION_PIN", settings={"trials_pin":"0"*64})
refuse("witness assigned a different calibration", "F06_TRIGGER_BRIDGE_CALIBRATION_BINDING",
       lambda t,w:w.update(calibrationPolicySha256="0"*64))
refuse("firmware other than calibrated firmware", "F06_TRIGGER_BRIDGE_CONFIGURATION",
       lambda t,w:w.update(firmwareConfigurationSha256="0"*64))
refuse("ASCOM property instead of trigger", "F06_TRIGGER_BRIDGE_SIGNAL",
       lambda t,w:w["sessions"][0].update(edgeSource="ASCOM.LastExposureStartTime"))
refuse("changed recorder counter", "F06_TRIGGER_BRIDGE_MONITOR",
       lambda t,w:w["sessions"][0].update(monitorCounterId="other"))
refuse("swapped device connection", "F06_TRIGGER_BRIDGE_SLOT",
       lambda t,w:w["sessions"][0]["frames"][2].update(connectionId="other"))
refuse("trigger edges beyond measured host return", "F06_CLOCK_EDGE_HOST_ORDER",
       lambda t,w:w["sessions"][0]["frames"][0].update(hostReadyQpc=w["sessions"][0]["frames"][0]["hostReturnQpc"]))
refuse("wrong bound frame digest passed downstream", "F06_CLOCK_FRAME_BINDING",
       lambda t,w:w["sessions"][0]["frames"][0].update(originalSha256="0"*64))
report = {"schema":"BKL051_F06_CALIBRATED_TRIGGER_BRIDGE_TEST_V1", "result":result,
          "negativeCases":negative, "inputsSynthetic":True, "cameraAcquired":False,
          "pixInsightStarted":False, "scientificClosures":0}
with output.open("x", encoding="utf-8", newline="\n") as f:
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False),file=f)
