"""Verify whether existing wider M20 data meet the frozen diffuse residual support rule."""
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json
import sys


def verified(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "08be9102945505c0300f52162b7a92b71216fe697a4b48b1c3f1772f84898037"
plan = json.loads(verified(root / "protocollo.json", authority))
archive, transfer, cygnus, runtime, output = map(Path, sys.argv[1:])
driver = transfer / "trasferisci.py"
source = verified(driver, plan["transferEngineSha256"]).decode("utf-8")
baseline = json.loads(verified(transfer / "riscontro.json", plan["transferReceiptSha256"]))
env = {"__file__": str(driver)}
original_argv = sys.argv
try:
    sys.argv = [str(driver), str(archive / "BKL046-MARS-ZTF-notti-indipendenti-20261206"),
                str(cygnus), str(runtime), str(output)]
    exec(compile(source[:source.index("\nmeasured = []")], str(driver), "exec"), env)
finally:
    sys.argv = original_argv

np, tools = env["np"], env["tools"]
field = next(f for f in env["plan"]["fields"] if f["name"] == "M20")
tools["plan"]["pairs"] = field["pairs"]
threshold = tools["plan"]["minGood"]
step = tools["plan"]["cellPx"]
narrow, narrow_origins = env["visits"](field)
wide_root = archive / "BKL046-MARS-ZTF-M20-copertura-1800-20261206"
wide_manifest = json.loads(verified(wide_root / "acquisizioni-v2.json", plan["wideManifestSha256"]))
nights = [night for pair in field["pairs"] for night in pair]
if sorted(wide_manifest["completeExposures"]) != sorted(nights):
    raise ValueError("Unexpected wide visit roster")
env["archive"] = wide_root
env["manifest"] = {"completePairs": env["manifest"]["completePairs"], "inputs": wide_manifest["inputs"]}
wide, wide_origins = env["visits"](field)
overlap = []
for night, small, large in zip(nights, narrow, wide, strict=True):
    x, y, x1, y1, sci, dq = small
    a, b, a1, b1, sci_w, dq_w = large
    if not (a <= x < x1 <= a1 and b <= y < y1 <= b1):
        raise ValueError(f"Wide crop does not contain its narrow footprint: {night}")
    cut = np.s_[y-b:y1-b, x-a:x1-a]
    np.testing.assert_array_equal(sci_w[cut], sci)
    np.testing.assert_array_equal(dq_w[cut], dq)
    overlap.append({"night": night, "pixelsVerifiedPerChannel": int(sci.size)})


def coverage(images):
    xmin, ymin = (max(v[i] for v in images) for i in (0,1))
    xmax, ymax = (min(v[i] for v in images) for i in (2,3))
    subsets = [v for k in range(1,5) for v in combinations(range(4),k)]
    counts = Counter()
    bit_counts = [Counter() for _ in images]
    fractions = []
    for y in range(((ymin+step-1)//step)*step, ymax-step+1, step):
        for x in range(((xmin+step-1)//step)*step, xmax-step+1, step):
            finite, good = [], []
            for index, (x0,y0,_,_,s,q) in enumerate(images):
                sl = np.s_[y-y0:y-y0+step, x-x0:x-x0+step]
                dq = q[sl]
                finite.append(np.isfinite(s[sl]))
                good.append(finite[-1] & (dq == 0))
                # DQ bits can overlap. Count each nonzero unsigned 16-bit value separately.
                bits, n = np.unique(dq.astype(np.uint16), return_counts=True)
                bit_counts[index].update({int(bits[i]):int(n[i]) for i in range(len(bits))})
            counts["geometry"] += 1
            counts["finiteOnly"] += np.mean(np.logical_and.reduce(finite)) >= threshold
            counts["perVisitWithoutPixelIntersection"] += min(np.mean(v) for v in good) >= threshold
            for indexes in subsets:
                valid = np.logical_and.reduce([good[i] for i in indexes])
                counts[indexes] += np.mean(valid) >= threshold
                if len(indexes) == 4:
                    fractions.append(float(np.mean(valid)))
    return {"detectorBoundsXYXY": [xmin,ymin,xmax,ymax], "fullyCoveredCells": int(counts["geometry"]),
            "finiteOnlyCells": int(counts["finiteOnly"]),
            "eachVisitPassesIndividually": int(counts["perVisitWithoutPixelIntersection"]),
            "samePixelIntersectionCells": [{"visits": [nights[i] for i in subset], "count": int(counts[subset])}
                                           for subset in subsets],
            "commonGoodFractionPercentiles": np.quantile(fractions, [0,.25,.5,.75,.9,1]).tolist(),
            "topDqValuesByVisit": [{"night": night, "valueAndPixelCount": c.most_common(6)}
                                   for night,c in zip(nights,bit_counts,strict=True)]}


def verify_cohort(images, origins):
    details = coverage(images)
    cells = tools["detector_cells"](images)
    cohorts = [tools["cohort"](cells,t) for t in env["plan"]["thresholds"]]
    if cohorts[0]["commonCells"] != details["samePixelIntersectionCells"][-1]["count"]:
        raise ValueError("Independent mask count disagrees with primary")
    return {"origins": origins, "coverage": details, "primary": cohorts[0], "sensitivity": cohorts[1:]}


small = verify_cohort(narrow, narrow_origins)
if {key: small[key] for key in ("origins","primary","sensitivity")} != {
        key: baseline["transfer"][1][key] for key in ("origins","primary","sensitivity")}:
    raise ValueError("Narrow archived baseline differs")
large = verify_cohort(wide, wide_origins)
receipt = {"schema": plan["schema"], "protocolSha256": authority, "sameVisitRoster": True,
           "overlapIdentity": overlap, "baselineExact": True, "narrow1000": small, "wide1800": large,
           "nativeExecutions": 0, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False) + "\n")

