"""Replay v470 and preserve celestial positions of the overlapping flagged pixels."""

from hashlib import sha256
import json
from pathlib import Path
import sys


root = Path(__file__).resolve().parent
source = root.parent / "BKL046-GO9433-Scie-Maschere-Appaiate-20261210/misura.py"
raw = source.read_bytes()
if sha256(raw).hexdigest() != "93b3de2495f75b52ffdb4a6c2acc5deB412B285648B4DA35F1FEF966DE08BA2D".lower():
    raise ValueError("v470 program changed")
code = raw.decode()
boundary = '    saturated = []'
new = '''    x, y = pixels.T
    valid = (x >= 0) & (x < flags.shape[1]) & (y >= 0) & (y < flags.shape[0])
    matching = pixels[valid]
    matching = matching[(flags[matching[:,1], matching[:,0]] & 4352) == 4352]
    world = w1.all_pix2world(matching, 0)
    if not len(matching) or not np.isfinite(world).all():
        raise ValueError("Invalid sky footprint")
'''
if code.count(boundary) != 1 or code.count('"priorSaturatedPeaks": saturated}') != 1:
    raise ValueError("v470 geometry changed")
code = code.replace(boundary, new + boundary).replace(
    '"priorSaturatedPeaks": saturated}',
    '"priorSaturatedPeaks": saturated, "footprintDegrees": world.tolist()}')
output = Path(sys.argv[-1])
exec(compile(code, str(source), "exec"), {"__name__": "__main__", "__file__": str(source)})
report = json.loads(output.read_bytes())
baseline = json.loads(source.with_name("riscontro.json").read_bytes())
footprints = []
for row in report["rows"]:
    positions = row["dqOverlap"].pop("footprintDegrees")
    if len(positions) != row["dqOverlap"]["regions"][0]["short256And4096Direct"]:
        raise ValueError("Sky footprint count changed")
    footprints.append({"visit": row["visit"], "ordinal": row["ordinal"], "positionsDegrees": positions})
if report != baseline:
    raise ValueError("v470 baseline did not reproduce")
output.write_text(json.dumps(footprints, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
