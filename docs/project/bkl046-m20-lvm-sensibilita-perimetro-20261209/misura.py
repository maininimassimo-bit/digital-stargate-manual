"""Compare the sensitivity of integrated M20 line ratios on matched support."""
from contextlib import redirect_stdout
from hashlib import file_digest
from io import StringIO
from itertools import product
import json
from pathlib import Path
import runpy
import sys

import numpy as np


source, inputs = map(Path, sys.argv[1:])
pins = {
    source: "05b60d87b13822074753327e2703b3b0857e5548f40b3afa86c7b49689383956",
    inputs / "dap-mirror.fits": "af6695b7d0a94dd2ca2641e8d8401bdac34df29c220e645b0420947b11da4658",
    inputs / "lvm15922.fits": "a71a37ee4f3d4738f419144c0feb9dd1acbebba57c058819f9ddab66f3b645f1",
    inputs / "misura.py": "c4c80a570da51a43cee05135d2b319d4333e225d9529126b634d05d32fd108f9",
}
for path, pin in pins.items():
    with path.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == pin, path.name

sys.argv[1] = str(inputs)
with redirect_stdout(StringIO()):
    original = runpy.run_path(str(source))
x, y = original["x"], original["y"]
keep = original["both"]
assert keep.sum() == 1630
estimates = dict(direct=original["direct"], pmkel=original["a"][:, :, 0])
paper = original["paper"]
ratios = original["ratios"]

regions = [dict(shape="full", offsetArcmin=[0, 0], extentArcmin=None, support=keep)]
for dx, dy in product((-2, -1, 0, 1, 2), repeat=2):
    east, north = x - dx, y - dy
    for half in (6, 7.5, 9):
        regions.append(dict(shape="square", offsetArcmin=[dx, dy], extentArcmin=half,
                            support=keep & (np.abs(east) <= half) & (np.abs(north) <= half)))
    for radius in (8, 10, 12):
        regions.append(dict(shape="circle", offsetArcmin=[dx, dy], extentArcmin=radius,
                            support=keep & (np.hypot(east, north) <= radius)))

observations = []
for region in regions:
    support = region.pop("support")
    assert support.sum() >= 300
    measured = {name: ratios(values[support].sum(axis=0)) for name, values in estimates.items()}
    observations.append(dict(**region, fibers=int(support.sum()), ratios=measured))

summary = {}
for ratio, reference in paper.items():
    summary[ratio] = {}
    for method in estimates:
        values = [row["ratios"][method][ratio] for row in observations]
        nearest = min(range(len(values)), key=lambda index: abs(values[index] - reference))
        summary[ratio][method] = dict(min=min(values), max=max(values),
            straddlesPaper=bool(min(values) <= reference <= max(values)),
            nearestRow=nearest, nearestFractionalDifference=(values[nearest] / reference - 1))

joint = {}
for method in estimates:
    discrepancies = [{name: row["ratios"][method][name] / value - 1
                      for name, value in paper.items()} for row in observations]
    nearest = min(range(len(observations)), key=lambda index: max(map(abs, discrepancies[index].values())))
    joint[method] = dict(row=nearest, fractionalDifferences=discrepancies[nearest],
                         maxAbsoluteFractionalDifference=max(map(abs, discrepancies[nearest].values())))

print(json.dumps(dict(jointMinimax=joint, exposure=15922, regions=len(observations), matchedFiberPool=int(keep.sum()),
                      paperRatios=paper, summaries=summary, observations=observations,
                      registeredFootprintOfPaper=False, independentExposureReprocessed=False,
                      absoluteCalibrationAccepted=False, scientificClosure=False), sort_keys=True))

