from hashlib import sha256
from pathlib import Path
import subprocess
import sys

base, node, output = map(Path, sys.argv[1:])
harness = base / "BKL051-F06-contatore-monotono-288-20261205/collauda.py"
raw = harness.read_bytes()
assert sha256(raw).hexdigest() == "b451820446856d8aa977ba07b2e149bdac57b9ec2efa53b82b33956c69855a0a"
readback_script = base / "BKL051-F06-rilettura-trigger-288-20261205/verifica.py"
readback_raw = readback_script.read_bytes()
readback_pin = "abab27e99499ca7e76da83b24685cfae5cde0bd6aec892b68153a209252935d2"
assert sha256(readback_raw).hexdigest() == readback_pin
readback = {"__file__": str(readback_script), "__name__": "f06_readback"}
exec(compile(readback_raw, str(readback_script), "exec"), readback)
original = raw.decode("utf-8")
point = 'previous = len(negative)'
assert original.count(point) == 1
transport = r"""
candidate = deepcopy(witness)
for session in candidate["sessions"]:
    transform(session, lambda tick: tick + 2**53 + 17)
config = policy["monitorConfigurationSha256"]
exports = []
for session in candidate["sessions"]:
    payload = {"schema": readback["SCHEMA"], "configurationSha256": config,
               "metadata": {key: session[key] for key in readback["METADATA"]},
               "events": [{key: row[key] for key in readback["EVENT"]} for row in session["frames"]]}
    raw_export = bridge.packet_bytes(payload)
    exports.append(raw_export)
    session["monitorOriginalSha256"] = bridge.sha(raw_export)
assert sum(row["matchedRawTriggerEvents"] for row in readback["reconcile"](
    candidate, exports, configuration_pin=config)) == 288

def node_transport(raw, code):
    return subprocess.run([str(node), "-e", code], input=raw,
                          capture_output=True, check=True, timeout=15).stdout

forward = 'const fs=require("node:fs"); process.stdout.write(fs.readFileSync(0))'
roundtrip = 'const fs=require("node:fs"); process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0,"utf8"))))'
forwarded = [node_transport(raw, forward) for raw in exports]
rewritten = [node_transport(raw, roundtrip) for raw in exports]
assert forwarded == exports
assert all(left != right for left, right in zip(exports, rewritten, strict=True))
ticks_changed = {"anchors": 0, "edgeEndpoints": 0}
for raw, altered in zip(exports, rewritten, strict=True):
    exact, cast = json.loads(raw), json.loads(altered)
    for left, right in zip(exact["metadata"]["anchors"], cast["metadata"]["anchors"], strict=True):
        ticks_changed["anchors"] += left["monitorTick"] != right["monitorTick"]
    for left, right in zip(exact["events"], cast["events"], strict=True):
        for key in ("startTriggerBracket", "endTriggerBracket"):
            ticks_changed["edgeEndpoints"] += sum(a != b for a,b in zip(left[key], right[key], strict=True))
assert all(ticks_changed.values())

def rejected(document, feeds):
    try:
        readback["reconcile"](document, feeds, configuration_pin=config)
    except ValueError as exc:
        return str(exc)
    raise AssertionError("altered export accepted")

hash_error = rejected(candidate, rewritten)
assert hash_error == "F06_TRIGGER_EXPORT_HASH"
rehashed = deepcopy(candidate)
for session, raw in zip(rehashed["sessions"], rewritten, strict=True):
    session["monitorOriginalSha256"] = bridge.sha(raw)
metadata_error = rejected(rehashed, rewritten)
assert metadata_error == "F06_TRIGGER_EXPORT_METADATA"
report = {"schema": "BKL051_F06_NODE_RECORDER_TRANSPORT_LAB_V1",
          "nodeVersion": subprocess.check_output([str(node), "--version"], text=True).strip(),
          "readbackCodeSha256": readback_pin, "exactForwardedEvents": 288,
          "roundedTicks": ticks_changed, "unmodifiedPinRefusal": hash_error,
          "recomputedPinRefusal": metadata_error, "syntheticFixture": True,
          "productionQualified": False, "admissionRequested": False}
with output.open("x", encoding="utf-8", newline="\\n") as stream:
    print(json.dumps(report, indent=2, sort_keys=True), file=stream)
"""
old_dispatch = '"output": output, "pin": pin}'
assert original.count(old_dispatch) == 1
original = original.replace(old_dispatch, '"output": output, "pin": pin, "node": node, "readback": readback, "readback_pin": readback_pin, "subprocess": subprocess}')
old_scope = '{"exercise": exercise, "pin": pin}'
assert original.count(old_scope) == 1
original = original.replace(old_scope, '{"exercise": exercise, "pin": pin, "node": node, "readback": readback, "readback_pin": readback_pin, "subprocess": subprocess}')
start = original.index(point)
stop = original.index('\n"""', start)
original = original[:start] + transport + original[stop:]
sys.argv = [str(harness), str(base), str(output)]
exec(compile(original, str(harness), "exec"), {"node": node, "readback": readback,
     "readback_pin": readback_pin, "subprocess": subprocess})