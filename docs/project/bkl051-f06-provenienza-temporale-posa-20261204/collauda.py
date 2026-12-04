"""Exercise clock and capture bindings without a camera or a production attestation."""
import copy
import csv
from fractions import Fraction
import importlib.util
from io import StringIO
import json
from pathlib import Path
import sys

module_path, roster_path, output = map(Path, sys.argv[1:])
spec = importlib.util.spec_from_file_location("edge", module_path)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
raw = roster_path.read_bytes()
roster = list(csv.DictReader(StringIO(raw.decode("utf-8"))))
host_hz, source_hz = 10_000_000, 1_000_000
t0, ref0 = 5_500_000_000, 2_500_000
scale = Fraction(100_000_120, 10_000_000)
period_ms = host_hz // 1000

def blob(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def reference(host):
    return round(Fraction(host - t0) / scale + ref0)

def anchor(host):
    tick = reference(host)
    h = t0 + round((tick - ref0)*scale)
    return {"monitorTick": tick, "hostQpcBracket": [h-150, h+150]}

sessions, references = [], []
for s in (1, 2):
    entries = [r for r in roster if int(r["session"]) == s]
    t = 1500
    blocks, edges = [], []
    clock_hash = tool.sha(f"fixture clock {s}".encode())
    for slot in entries:
        i = int(slot["frame"])
        if i == 0:
            blocks.append({"id": slot["blockId"], "frames": []})
        if i == 1:
            t += 300 if slot["gapLabel"] == "short" else 1400
        exp = 100 if slot["durationLabel"] == "D1" else 350
        start, end = (t0 + v * period_ms for v in (t, t + exp))
        name = slot["expectedLeaf"]
        digest = tool.sha(f"fixture file {name}".encode())
        frame = {"name": name, "sha256": digest, "startMs": t, "endMs": t + exp, "exposureMs": exp}
        if i == 0:
            blocks[-1]["prior"] = frame
        else:
            blocks[-1]["frames"].append(frame)
        edges.append({"blockSequence": int(slot["blockSequence"]), "blockId": slot["blockId"], "frame": i,
                      "originalName": name, "originalSha256": digest,
                      "hostCommandQpc": start - 1000, "hostReturnQpc": start + 1000,
                      "hostReadyQpc": end + 3000,
                      "startMonitorBracket": [reference(start) - 40, reference(start) + 40],
                      "endMonitorBracket": [reference(end) - 40, reference(end) + 40]})
        t += exp + 90
    sessions.append({"session": s, "clockAlignmentAttestationSha256": clock_hash, "blocks": blocks})
    references.append({"session": s, "hostClock": "windows_qpc",
                       "edgeSource": "independent_sensor_exposure_active_monitor",
                       "hostFrequencyHz": host_hz, "monitorFrequencyHz": source_hz,
                       "sessionOriginHostQpc": t0, "rateErrorPpm": 4,
                       "monitorOriginalSha256": tool.sha(f"fixture monitor {s}".encode()),
                       "clockAlignmentAttestationSha256": clock_hash,
                       "anchors": [anchor(t0 + a * period_ms) for a in range(0, t + 6200, 6200)],
                       "frames": edges})
telemetry = blob(sessions)
evidence = {"schema": "BKL051_F06_DECLARED_PHYSICAL_EDGE_EVIDENCE_V1", "telemetrySha256": tool.sha(telemetry),
            "toleranceUs": 1000, "sessions": references}
good = tool.validate(raw, telemetry, blob(evidence), tolerance_us=1000, rate_error_ppm=4)

cases = []
def refuse(name, code, mutate):
    t = copy.deepcopy(sessions)
    w = copy.deepcopy(evidence)
    mutate(t, w)
    encoded = blob(t)
    if name != "unbound_telemetry":
        w["telemetrySha256"] = tool.sha(encoded)
    try:
        tool.validate(raw, encoded, blob(w), tolerance_us=1000, rate_error_ppm=4)
    except ValueError as exc:
        if str(exc) != code:
            raise AssertionError(f"{name}: expected {code}, got {exc}") from exc
    else:
        raise AssertionError(f"{name}: negative case accepted")
    cases.append({"case": name, "error": code})

refuse("ascom_getter_instead_of_physical_edge", "F06_CLOCK_SOURCE",
       lambda t,w: w["sessions"][0].update(edgeSource="ASCOM.LastExposureStartTime"))
refuse("host_return_instead_of_exposure_start", "F06_CLOCK_START_OUTSIDE_TOLERANCE",
       lambda t,w: t[0]["blocks"][0]["prior"].update(startMs=2000))
refuse("unbound_telemetry", "F06_CLOCK_TELEMETRY_PIN",
       lambda t,w: t[0]["blocks"][0]["prior"].update(startMs=2000))
refuse("moved_clock_anchor", "F06_CLOCK_ANCHOR_INCONSISTENT",
       lambda t,w: w["sessions"][0]["anchors"][1].update(hostQpcBracket=[0, 1]))
refuse("outside_anchored_monotonic_span", "F06_CLOCK_EDGE_UNBRACKETED",
       lambda t,w: w["sessions"][0]["frames"][0].update(startMonitorBracket=[1, 2]))
refuse("different_frame_hash", "F06_CLOCK_FRAME_BINDING",
       lambda t,w: w["sessions"][0]["frames"][0].update(originalSha256="0"*64))
refuse("different_clock_attestation", "F06_CLOCK_ATTESTATION_BINDING",
       lambda t,w: w["sessions"][0].update(clockAlignmentAttestationSha256="0"*64))
refuse("image_ready_before_measured_end", "F06_CLOCK_EDGE_HOST_ORDER",
       lambda t,w: w["sessions"][0]["frames"][0].update(hostReadyQpc=t0))
refuse("wrong_capture_slot", "F06_CLOCK_SLOT_BINDING",
       lambda t,w: w["sessions"][0]["frames"][0].update(frame=1))
refuse("widened_tolerance_declared_by_witness", "F06_CLOCK_TOLERANCE_POLICY",
       lambda t,w: w.update(toleranceUs=99_000))
refuse("narrowed_drift_declared_by_witness", "F06_CLOCK_RATE_POLICY",
       lambda t,w: w["sessions"][0].update(rateErrorPpm=0))
def widen_edge(t, w):
    f = w["sessions"][0]["frames"][0]
    lo, hi = f["startMonitorBracket"]
    f["startMonitorBracket"] = [lo-2000, hi+2000]
    f["hostCommandQpc"] -= 50000
refuse("midpoint_plausible_but_full_edge_interval_too_wide", "F06_CLOCK_START_OUTSIDE_TOLERANCE", widen_edge)
result={"schema": "BKL051_F06_EXPOSURE_EDGE_PREFLIGHT_TEST_V1", "result": good, "refusals": cases,
        "clockAndEdgeInputsAreSynthetic": True, "cameraAcquired": False, "pixInsightStarted": False,
        "nativeAdmissionRequested": False, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as target:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=target)
