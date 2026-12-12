from hashlib import sha256
import json
import math
from pathlib import Path

here = Path(__file__).parent
baseline = here.parent / "BKL046-DECam-S12-flussi-sorgenti-v556"
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


code = read(baseline / "verifica.py", plan["baselineCodeSha256"]).decode()
read(baseline / "protocollo.json", plan["baselinePlanSha256"])
original = json.loads(read(baseline / "riscontro.json", plan["baselineResultSha256"]))
prefix, marker, _ = code.partition("\nsources = ")
if not marker:
    raise ValueError("Missing original driver boundary")
namespace = {"__file__": str(baseline / "verifica.py")}
exec(compile(prefix, str(baseline / "verifica.py"), "exec"), namespace)
np = namespace["np"]
cfg = namespace["plan"]
aperture, scale = namespace["aperture"], namespace["scale"]
sources = json.loads(read(namespace["science"] / "acquisizione.json", cfg["acquisitionSha256"]))["visits"]
maps = json.loads(read(namespace["weight"] / "acquisizione.json", cfg["weightSha256"]))["visits"]
pairs_file = here.parent / "BKL046-DECam-bordi-holdout-NOIRLab-v518/selezione.json"
pairs = json.loads(read(pairs_file, cfg["selectionSha256"]))["selected"]


def center(frame, xy):
    x, y = xy
    inner, outer = plan["centroidBackgroundAnnulus"]
    i, j = int(np.floor(y)), int(np.floor(x))
    cut = (slice(i-outer, i+outer+1), slice(j-outer, j+outer+1))
    yy, xx = np.ogrid[i-outer:i+outer+1, j-outer:j+outer+1]
    d2 = (xx - x)**2 + (yy - y)**2
    image, dq, weight = (frame[key][cut] for key in ("sci", "dq", "weight"))
    valid = np.isfinite(image) & (dq == 0) & np.isfinite(weight) & (weight > 0)
    core = d2 <= plan["centroidCoreRadius"]**2
    ring = (d2 >= inner**2) & (d2 <= outer**2)
    if not valid[core].all() or np.count_nonzero(ring & valid) < plan["minimumAnnulusCoverage"] * ring.sum():
        return None
    bg = float(np.median(image[ring & valid]))
    amp = np.maximum(image[core] - bg, 0)
    total = float(amp.sum())
    if total <= 0:
        return None
    new = np.array([(amp * np.broadcast_to(xx, d2.shape)[core]).sum(),
                    (amp * np.broadcast_to(yy, d2.shape)[core]).sum()]) / total
    shift = float(np.linalg.norm(new - xy))
    if shift > plan["maximumCenterShift"]:
        return None
    return new, shift


def rows_for(data, variant, radius):
    return np.array([(*r[variant][0][radius], *r[variant][1][radius]) for r in data])


def metrics(train, test):
    k = float(np.median(train[:, 2] / train[:, 0]))
    delta = test[:, 2] - k * test[:, 0]
    z = delta / np.sqrt(test[:, 3] + k*k*test[:, 1])
    s = scale(z)
    return {
        "train": len(train), "held": len(test), "relativeScale": k, "heldStandardizedMad": s,
        "heldWithinOneSigma": float(np.mean(np.abs(z) <= 1)),
        "heldRelativeAbsoluteResidualP95": float(np.quantile(np.abs(delta / (k*test[:, 0])), .95)),
        "withinTolerance": abs(s - 1) <= cfg["scaleTolerance"],
    }


def growth(rows, variant):
    f = rows_for(rows, variant, 8)
    g = rows_for(rows, variant, 12)
    if np.any((f[:, 0] <= 0) | (f[:, 2] <= 0) | (g[:, 0] <= 0) | (g[:, 2] <= 0)):
        raise ValueError("Nonpositive flux in growth diagnostic")
    change = np.log(f[:, 2] / g[:, 2]) - np.log(f[:, 0] / g[:, 0])
    return {"medianLogTargetOverReference": float(np.median(change)),
            "logRobustScale": scale(change),
            "absoluteLogP95": float(np.quantile(np.abs(change), .95))}


results = []
for pair, prior in zip(pairs, original["pairs"], strict=True):
    ref, tgt = pair["referenceVisit"], pair["targetVisit"]
    if (ref, tgt) != (prior["reference"], prior["target"]):
        raise ValueError("Frozen visits differ")
    a, awcs = namespace["load"](ref, sources[ref], maps[ref])
    b, bwcs = namespace["load"](tgt, sources[tgt], maps[tgt])
    detected, _ = namespace["bright_peaks"](a)
    points = detected[namespace["isolated"](detected, cfg["isolationRadius"])]
    mapped = bwcs.all_world2pix(awcs.all_pix2world(points.astype(np.float64), 0), 0, quiet=True)
    full, common = ([], []), ([], [])
    for p, q in zip(points, mapped, strict=True):
        f, g = aperture(a, p), aperture(b, q)
        if f is None or g is None or f[8][0] / np.sqrt(f[8][1]) < cfg["minimumReferenceSignalToDiagonalNoise"]:
            continue
        fold = int(p[1] // cfg["splitStripeRows"]) % 2
        record = {"forced": (f, g)}
        full[fold].append(record)
        c, d = center(a, p), center(b, q)
        if c is None or d is None:
            continue
        cf, cg = aperture(a, c[0]), aperture(b, d[0])
        if cf is None or cg is None:
            continue
        record.update(recentered=(cf, cg), shifts=(c[1], d[1]))
        common[fold].append(record)
    if min(map(len, common)) < plan["expectedMinimumCommonPerFold"]:
        raise ValueError("Too few common sources")
    measures = {}
    for radius in cfg["radii"]:
        observed = metrics(*(rows_for(fold, "forced", radius) for fold in full))
        expected = prior["apertures"][str(radius)]
        checks = ("heldStandardizedMad", "heldRelativeAbsoluteResidualP95", "heldWithinOneSigma")
        if (any(observed[key] != expected[key] for key in ("train", "held"))
                or any(not math.isclose(observed[key], expected[key], rel_tol=1e-12) for key in checks)):
            raise ValueError("Unfiltered v556 baseline did not reproduce")
        forced, recentered = (metrics(*(rows_for(fold, variant, radius) for fold in common))
                              for variant in ("forced", "recentered"))
        measures[radius] = {"forcedSameSources": forced, "recenteredSameSources": recentered,
                            "madChangeFraction": recentered["heldStandardizedMad"] / forced["heldStandardizedMad"] - 1}
    shifts = np.array([row["shifts"] for row in common[1]])
    results.append({
        "proposal": pair["proposal"], "reference": ref, "target": tgt,
        "fullCounts": list(map(len, full)), "commonCounts": list(map(len, common)),
        "heldCentroidShiftP95ReferenceTarget": np.quantile(shifts, .95, axis=0).tolist(),
        "heldGrowth": {v: growth(common[1], v) for v in ("forced", "recentered")},
        "apertures": measures,
    })
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
                  "originalBaselineRecovered": True, "pairs": results,
                  "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True, allow_nan=False))
