from hashlib import sha256
from pathlib import Path
import sys

base, output = map(Path, sys.argv[1:])
prior = base / "BKL051-F06-trigger-out-288-20261205"
harness = prior / "collauda.py"
legacy = base / "BKL051-F06-trigger-out-legame-temporale-20261204/collauda.py"
raw = harness.read_bytes()
pin = "8aad21023e83977e1fbc8189f9556030f11b45b499d1749812afef8646b27100"
assert sha256(raw).hexdigest() == pin
text = raw.decode("utf-8")
old = 'exec(compile(text,str(test),"exec"),{"base":base,"bridge":bridge,"output":output})'
assert text.count(old) == 1
exercise = """
def transform(session, mapping):
    for anchor in session["anchors"]:
        anchor["monitorTick"] = mapping(anchor["monitorTick"])
    for frame in session["frames"]:
        for key in ("startTriggerBracket", "endTriggerBracket"):
            frame[key] = [mapping(tick) for tick in frame[key]]

def projection(result):
    return result["checkedFrames"], result["frameTreatment"], result["clock"]["sessions"]

positive = {}
for offset in (2**53 + 17, 2**64 - 2**48):
    changed = deepcopy(witness)
    for session in changed["sessions"]:
        transform(session, lambda tick: tick + offset)
    observed = verify(changed)
    assert projection(observed) == projection(result)
    positive[str(offset)] = observed["checkedFrames"]

def rollover(telemetry, evidence):
    session = evidence["sessions"][0]
    rows = session["frames"]
    end = rows[71]["endTriggerBracket"][1]
    start = rows[72]["startTriggerBracket"][0]
    assert end + 1 < start
    split = (end + start) // 2
    transform(session, lambda tick: (tick - split) % 2**32)

def reset_anchors(telemetry, evidence):
    anchors = evidence["sessions"][0]["anchors"]
    anchors[-1]["monitorTick"] = anchors[0]["monitorTick"]

def jump_host_anchor(telemetry, evidence):
    last = evidence["sessions"][0]["anchors"][-1]
    last["hostQpcBracket"] = [qpc + 10**12 for qpc in last["hostQpcBracket"]]

previous = len(negative)
refuse("recorder rollover between exposures", "F06_TRIGGER_BRIDGE_RAW_EDGE_ORDER", rollover)
refuse("counter reset in anchor sequence", "F06_CLOCK_ANCHOR_ORDER", reset_anchors)
refuse("forward discontinuity in host anchor", "F06_CLOCK_ANCHOR_INCONSISTENT", jump_host_anchor)
report = {"schema": "BKL051_F06_MONOTONIC_COUNTER_LAB_V1", "fixtureHarnessSha256": pin,
          "syntheticFixture": True, "positiveOffsetsAndFrames": positive,
          "validatedClockSummary": result["clock"]["sessions"], "frameTreatment": result["frameTreatment"],
          "counterRefusals": negative[previous:], "productionQualified": False,
          "admissionRequested": False, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\\n") as stream:
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False), file=stream)
"""
dispatch = """cut = text.index('report = {"schema":')
exec(compile(text[:cut] + exercise, str(test), "exec"),
     {"base": base, "bridge": bridge, "output": output, "pin": pin})
"""
sys.argv = [str(harness), str(base), str(prior / "verifica.py"), str(legacy), str(output)]
exec(compile(text.replace(old, dispatch), str(harness), "exec"), {"exercise": exercise, "pin": pin})