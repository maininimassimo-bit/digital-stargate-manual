"""Transfer the frozen recorded-night mask and diffuse injection to a third ZTF field."""
from hashlib import sha256
import json
from pathlib import Path
import sys

MASK_PIN = "a752a5529011ba4c84ac100fecc316bcdbdfab06ade54b1edc89edf3310c561e"
ACQUISITION_PIN = "b82a16eb63ffe56ed028daf4d89e2abbc4ce57aca15ebcdd32af037cb88ca665"

def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value

data, original, previous, runtime, injection, mask, output = map(Path, sys.argv[1:])
manifest = json.loads(pinned(data / "acquisizione.json", ACQUISITION_PIN))
plan = json.loads(pinned(data / "piano.json", manifest["planSha256"]))
if plan["field"] != "Cygnus" or plan["selectionUsesPixelValues"] or len(plan["nights"]) != 4:
    raise ValueError("Unexpected validation cohort")
if plan["instrumentGroup"][0] in (282, 408):
    raise ValueError("Validation uses a development field")
script = mask / "maschera.py"
text = pinned(script, MASK_PIN).decode("utf-8-sig")
prefix = text[:text.index("\nfields = {}")]
saved = sys.argv
env = {}
try:
    sys.argv = [str(script), *map(str, (original, previous, runtime, injection, output))]
    exec(compile(prefix, str(script), "exec"), env)
finally:
    sys.argv = saved

tools = env["helpers_env"]
helper = tools["helpers"]
roster = {night["filefracday"]: {} for night in plan["nights"]}
for entry in manifest["inputs"]:
    if entry["field"] != "Cygnus" or entry["role"] in roster[entry["referenceId"]]:
        raise ValueError("Duplicate or foreign acquisition member")
    roster[entry["referenceId"]][entry["role"]] = entry
visits = helper["read_visits"](data, "Cygnus", roster, tools["fits"], tools["WCS"], env["np"])
prior = helper["measure_field"](visits, tools["protocol"], env["np"])
tools["prior"] = {"fields": {"Cygnus": prior}}
driver = injection / "inietta.py"
base_code = tools["verified"](driver, env["DRIVER_PIN"]).decode("utf-8-sig")
analysis = base_code[base_code.index("def analyze("):base_code.index("\nfields = {}")]
exec(compile(analysis, str(driver), "exec"), tools)
baseline = tools["analyze"]("Cygnus", visits)
env["baseline"] = {"fields": {"Cygnus": baseline}}
masks = env["run"]("Cygnus", visits)
receipt = {"schema": "BKL046_ZTF_DIFFUSE_INDEPENDENT_MASK_TRANSFER_V1",
           "pins": {"acquisition": ACQUISITION_PIN, "plan": manifest["planSha256"],
                    "pixelInjectionDriver": env["DRIVER_PIN"], "maskDriver": MASK_PIN},
           "cohort": plan, "baselineInjections": baseline, "crossNightMasks": masks,
           "maskParametersRetuned": False, "nativeExecutions": 0, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n")
