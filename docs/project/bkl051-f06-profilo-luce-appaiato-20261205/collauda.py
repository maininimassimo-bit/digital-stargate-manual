import hashlib
import json
from pathlib import Path
import runpy
import sys

module, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np

profile = runpy.run_path(str(module))["profile"]
side = 512
dark = np.full((side, side), 1000, dtype=np.uint16)
background = np.full((side, side), 11000, dtype=np.uint16)
uniform = np.full((side, side), 13000, dtype=np.uint16)
changed = uniform.copy()
changed[:, :side//4] += 240
changed[:, -side//4:] -= 240
bound = (1.199, 1.201)
u = profile(uniform, background, dark, dark, q_bounds=bound, np=np)
v = profile(changed, background, dark, dark, q_bounds=bound, np=np)
assert u["globalRatio"] == v["globalRatio"] == 1.2
assert u["globalRatioInsideMonitor"] and v["globalRatioInsideMonitor"]
assert u["maxAbsoluteRelativeToGlobal"] == 0
assert np.isclose(v["maxAbsoluteRelativeToGlobal"], .02, rtol=0, atol=1e-14)
limits = [tile["relativeToMonitor"] for tile in v["tiles"]]
assert sum(lo > 0 for lo, _ in limits) == 4 and sum(hi < 0 for _, hi in limits) == 4
zero_tile = uniform.copy()
zero_tile[:side//4, :side//4] = 1000
rejections = {}
for name, selected, monitor in [
    ("badGeometry", uniform[:-1], bound),
    ("badType", uniform.astype(np.int16), bound),
    ("badRatio", uniform, (1.21, 1.19)),
    ("noNetSignalInTile", zero_tile, bound),
]:
    try:
        profile(selected, background, dark, dark, q_bounds=monitor, np=np)
    except ValueError as exc:
        rejections[name] = str(exc)
    else:
        raise AssertionError(name)
result = {
    "scope": "Synthetic shape-change control. No confidence interval and no camera data.",
    "sourceSha256": hashlib.sha256(module.read_bytes()).hexdigest(),
    "monitorBoundsFixture": bound, "uniformFixture": u, "redistributedFixture": v,
    "rejections": rejections, "cameraQualified": False, "admissionRequested": False,
}
with output.open("x", encoding="utf-8", newline="\n") as f:
    json.dump(result, f, sort_keys=True, indent=2)
    f.write("\n")
