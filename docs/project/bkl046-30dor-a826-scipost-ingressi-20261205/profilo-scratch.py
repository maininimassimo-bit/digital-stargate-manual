"""Quantify the A826 per-pose scratch requirement from the original ESO log."""
from decimal import Decimal
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import re
import sys

log, inventory, output = map(Path, sys.argv[1:])
raw = log.read_bytes()
source = json.loads(inventory.read_bytes())
anchor = sha256(raw).hexdigest()
if anchor != "c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39":
    raise ValueError("Unexpected original ESO log")
text = raw.decode()
combine_inputs = re.findall(r"(?m)^\[MUSE\.[^\]]+_tpl\.rblog\].*Total size of 4 raw input frames\s*=\s*(\d+\.\d+) MB", text)
if len(combine_inputs) != 1:
    raise ValueError("Combined reduced-table input log is ambiguous")
aggregate_reduced = int(Decimal(combine_inputs[0])*1_000_000)
if len(source["stages"]) != 4:
    raise ValueError("Expected A826 4 poses")
rows = []
for stage in source["stages"]:
    prefix = rf"(?m)^\[{re.escape(stage['id'])}\.rblog\]"
    reference = re.findall(prefix + r".*Output cube size (\d+) x (\d+) x (\d+) \(fit to data\)", text)
    science_inputs = re.findall(prefix + r".*Total size of 24 raw input frames\s*=\s*(\d+\.\d+) MB", text)
    if len(reference) != 1 or len(science_inputs) != 1:
        raise ValueError(f"{stage['id']}: ambiguous size or shape")
    xyz = list(map(int,reference[0]))
    input_size = int(Decimal(science_inputs[0])*1_000_000)
    grid = prod(xyz)
    image_bytes = 12*grid
    subtotal = input_size + image_bytes + aggregate_reduced//4
    rows.append({"stage":stage["id"], "cubeXyz":xyz,"historicalInputBytesRounded":input_size,
                 "oneFloat32DataStatInt32DqCubePayloadBytes":image_bytes,
                 "inputPlusOneCubePlusMeanReducedTableBytes":subtotal})
report = {
    "historicalLogSha256": anchor,
    "historicalFourReducedTablesBytesRounded": aggregate_reduced,
    "meanReducedTableUsedOnlyForPlanningBytes": aggregate_reduced//4,
    "stages": rows,
    "excludes": ["OBJECT_RESAMPLED", "IMAGE_FOV", "FITS and filesystem overhead", "temporary buffers and output transfer copies"],
    "allocation": {"scratchVolume":"H","initialPerPoseScratchTargetGiB":40,
                   "requireFreeSpaceAndMeasurePeakInFirstTrial":True},
    "localScratchCapacityConfirmed":False,
    "recipeExecuted":False,
}
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(report, out, sort_keys=True, indent=2)
    out.write("\n")