from hashlib import sha256
from pathlib import Path
import runpy
import sys
import tempfile

base, output = map(Path, sys.argv[1:])
readback_script = Path(__file__).with_name("verifica.py")
prior = base / "BKL051-F06-trigger-out-288-20261205"
harness = prior / "collauda.py"
legacy = base / "BKL051-F06-trigger-out-legame-temporale-20261204/collauda.py"
raw = harness.read_bytes()
assert sha256(raw).hexdigest() == "8aad21023e83977e1fbc8189f9556030f11b45b499d1749812afef8646b27100"
readback = runpy.run_path(str(readback_script))
text = raw.decode("utf-8")
old = 'exec(compile(text,str(test),"exec"),{"base":base,"bridge":bridge,"output":output})'
assert text.count(old) == 1
exercise = """
item = deepcopy(witness)
telemetry_bytes = bridge.packet_bytes(telemetry)
item["telemetrySha256"] = bridge.sha(telemetry_bytes)
config = policy["monitorConfigurationSha256"]
exports = []
for session in item["sessions"]:
    captured = {"schema": readback["SCHEMA"], "configurationSha256": config,
                "metadata": {key: session[key] for key in readback["METADATA"]},
                "events": [{key: frame[key] for key in readback["EVENT"]} for frame in session["frames"]]}
    raw_export = bridge.packet_bytes(captured)
    exports.append(raw_export)
    session["monitorOriginalSha256"] = bridge.sha(raw_export)
with tempfile.TemporaryDirectory(prefix="f06-trigger-readback-") as tmp:
    folder = Path(tmp)
    paths = [folder / name for name in ("roster.csv","telemetry.json","trigger.json","policy.json",
                                       "trials.json","export1.json","export2.json")]
    for path, data in zip(paths, (roster_path.read_bytes(), telemetry_bytes, bridge.packet_bytes(item),
                                  policy_raw, trials_raw, *exports), strict=True):
        path.write_bytes(data)
    outcome = readback["run"](paths, config_pin=config, **pinned)
assert outcome["calibratedTiming"]["checkedFrames"] == 288
assert outcome["calibratedTiming"]["frameTreatment"] == {"remain": 268, "firstAfterReconnect": 4,
                                                         "reconnectFollowingEnvelope": 16}
refusals = {}
def reject(label, expected, mutate, *, rehash=True):
    altered = deepcopy(item)
    event_export = json.loads(exports[0])
    mutate(event_export)
    modified = bridge.packet_bytes(event_export)
    if rehash:
        altered["sessions"][0]["monitorOriginalSha256"] = bridge.sha(modified)
    try:
        readback["reconcile"](altered, (modified, exports[1]), configuration_pin=config)
    except ValueError as exc:
        assert str(exc) == expected, str(exc)
    else:
        raise AssertionError(label)
    refusals[label] = expected

def swap_events(value):
    rows = value["events"]
    rows[96], rows[97] = rows[97], rows[96]

reject("bytes_changed", "F06_TRIGGER_EXPORT_HASH",
       lambda e: e["events"][96].update(startTriggerBracket=[1, 2]), rehash=False)
reject("edge_changed_and_rehashed", "F06_TRIGGER_EXPORT_EVENT",
       lambda e: e["events"][96].update(startTriggerBracket=[1, 2]))
reject("image_digest_changed_and_rehashed", "F06_TRIGGER_EXPORT_EVENT",
       lambda e: e["events"][96].update(originalSha256="0"*64))
reject("missing_event_and_rehashed", "F06_TRIGGER_EXPORT_EVENT_COUNT", lambda e: e["events"].pop(96))
reject("swapped_events_and_rehashed", "F06_TRIGGER_EXPORT_EVENT", swap_events)
reject("anchor_changed_and_rehashed", "F06_TRIGGER_EXPORT_METADATA",
       lambda e: e["metadata"]["anchors"][0].update(hostQpcBracket=[0,5]))
reject("configuration_changed_and_rehashed", "F06_TRIGGER_EXPORT_CONFIGURATION",
       lambda e: e.update(configurationSha256="0"*64))
outcome["syntheticFixture"] = True
outcome["exportRefusals"] = refusals
outcome["bridgeRefusals"] = negative
with output.open("x", encoding="utf-8", newline="\\n") as stream:
    print(json.dumps(outcome, indent=2, sort_keys=True, allow_nan=False), file=stream)
"""
dispatch = """cut = text.index('report = {"schema":')
exec(compile(text[:cut] + exercise, str(test), "exec"),
     {"base":base, "bridge":bridge, "output":output, "readback":readback, "tempfile":tempfile})
"""
sys.argv = [str(harness), str(base), str(prior / "verifica.py"), str(legacy), str(output)]
exec(compile(text.replace(old, dispatch), str(harness), "exec"),
     {"readback": readback, "tempfile": tempfile, "exercise": exercise})
