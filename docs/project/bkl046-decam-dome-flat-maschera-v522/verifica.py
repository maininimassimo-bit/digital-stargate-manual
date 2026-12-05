import hashlib
import io
import itertools
import json
from contextlib import redirect_stdout
from pathlib import Path

here = Path(__file__).parent
config_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(config_bytes)
source = here.parent / plan["source"]


def verified(name, pin):
    content = (source / name).read_bytes()
    if hashlib.sha256(content).hexdigest() != plan[pin]:
        raise ValueError(f"Pin difforme: {name}")
    return content


code = verified("verifica.py", "sourceCodeSha256").decode()
verified("protocollo-misura.json", "sourceProtocolSha256")
baseline = json.loads(verified("riscontro.json", "baselineSha256"))
hook = "        n = valid.reshape"
if code.count(hook) != 1:
    raise ValueError("Punto di osservazione ambiguo")
observed = {}
scope = {"__file__": str(source / "verifica.py")}


def capture(record, amplifier, active, corrected):
    np = scope["np"]
    finite = np.isfinite(corrected)
    states = np.select([~finite, corrected <= 0, active >= 30000], [1, 2, 3], default=0)
    counts = np.stack([(states == code).reshape(256, 16, 64, 16).sum(axis=(1, 3))
                       for code in (0, 1, 2, 3)], axis=-1)
    observed.setdefault(record["archiveMd5"], {})[amplifier] = counts


binding = "        capture(record, amplifier, active, corrected)\n"
scope["capture"] = capture
stdout = io.StringIO()
with redirect_stdout(stdout):
    exec(compile(code.replace(hook, binding + hook), "verified-v521-coverage.py", "exec"), scope)
if json.loads(stdout.getvalue()) != baseline:
    raise ValueError("Replay v521 difforme")
np = scope["np"]
sides = np.stack([scope["x"], 2048 - scope["x"], scope["y"], 4096 - scope["y"]])
nearest = np.argmin(sides, axis=0)
distance = np.min(sides, axis=0)
regions = {}
for side, name in enumerate(("x-low", "x-high", "y-low", "y-high")):
    for low in (0, 16, 32, 48):
        regions[f"{name}/{low}-{low+16}"] = (nearest == side) & (distance >= low) & (distance < low + 16)

frames = []
all_bad = []
for md5, amplifiers in observed.items():
    combined = np.concatenate([amplifiers["B"], amplifiers["A"]], axis=1)
    bad = combined[:, :, 0] < 231
    all_bad.append(bad)
    rows = {}
    for key, region in regions.items():
        bad_region = bad & region
        totals = combined[bad_region].sum(axis=0).tolist()
        rows[key] = {"blocks": int(region.sum()), "excludedBlocks": int(bad_region.sum()),
                     "nonfinitePixelsInExcludedBlocks": totals[1],
                     "nonpositivePixelsInExcludedBlocks": totals[2],
                     "screenedHighPixelsInExcludedBlocks": totals[3]}
    frames.append({"archiveMd5": md5, "strata": rows})

comparisons = []
averages = scope["averages"]
for ref, target in itertools.combinations(sorted(averages), 2):
    relative = averages[target] / averages[ref] - 1
    cells = {}
    for name, region in regions.items():
        supported = relative[region & np.isfinite(relative)]
        coverage = len(supported) / int(region.sum())
        cells[name] = {"coverage": coverage, "p95AbsoluteFraction":
                       float(np.quantile(np.abs(supported), .95)) if coverage >= .8 else None}
    comparisons.append({"reference": ref, "target": target, "strata": cells})
edge = distance < 64
print(json.dumps({"schema": plan["schema"], "protocolSha256": hashlib.sha256(config_bytes).hexdigest(),
                  "v521BaselineReplayed": True, "frames": frames, "comparisons": comparisons,
                  "edgeUnsupportedAllFrames": int((edge & np.logical_and.reduce(all_bad)).sum()),
                  "edgeUnsupportedAnyFrame": int((edge & np.logical_or.reduce(all_bad)).sum()),
                  "scientificClosure": False}, indent=2, sort_keys=True))
