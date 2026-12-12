from hashlib import sha256
import json
from pathlib import Path

here = Path(__file__).parent
base = here.parent / "BKL046-DECam-S12-flussi-sorgenti-v556"
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


code = read(base / "verifica.py", plan["baselineCodeSha256"]).decode()
read(base / "protocollo.json", plan["baselinePlanSha256"])
prefix, marker, _ = code.partition("\nsources = ")
if not marker:
    raise ValueError("Missing original driver boundary")
namespace = {"__file__": str(base / "verifica.py")}
exec(compile(prefix, str(base / "verifica.py"), "exec"), namespace)
np = namespace["np"]
cfg = namespace["plan"]
scale = namespace["scale"]
sources = json.loads(read(namespace["science"] / "acquisizione.json", cfg["acquisitionSha256"]))["visits"]
maps = json.loads(read(namespace["weight"] / "acquisizione.json", cfg["weightSha256"]))["visits"]
pairs_file = here.parent / "BKL046-DECam-bordi-holdout-NOIRLab-v518/selezione.json"
pairs = json.loads(read(pairs_file, cfg["selectionSha256"]))["selected"]


def support(xy, width, mode):
    if mode == "nearest":
        x, y = np.floor(xy + .5).astype(np.int64).T
        return (y*width + x)[:, None], np.ones((len(x), 1))
    xy0 = np.floor(xy).astype(np.int64)
    x, y = xy0.T
    dx, dy = (xy - xy0).T
    native = y*width + x
    indices = np.stack((native, native+1, native+width, native+width+1), axis=1)
    weights = np.stack(((1-dx)*(1-dy), dx*(1-dy), (1-dx)*dy, dx*dy), axis=1)
    return indices, weights


def uncertainty(ids, weights, variance, coefficients):
    contributions = (coefficients[:, None] * weights).ravel()
    original = ids.ravel()
    diagonal = float(np.sum(contributions**2 * variance[original]))
    used, inverse = np.unique(original, return_inverse=True)
    total = np.bincount(inverse, weights=contributions)
    upstream = float((total**2) @ variance[used])
    return diagonal, upstream


def check_formula():
    xy = np.array([[2.5, 3.5], [3.5, 3.5]])
    ids, weights = support(xy, 10, "bilinear")
    var = np.ones(100)
    for coefficients, expected in (([1, 1], (.5, .75)), ([1, -1], (.5, .25))):
        np.testing.assert_allclose(uncertainty(ids, weights, var, np.array(coefficients)), expected,
                                   rtol=0, atol=1e-14)
    ids, weights = support(xy, 10, "nearest")
    np.testing.assert_allclose(uncertainty(ids, weights, var, np.ones(2)), (2, 2), rtol=0, atol=1e-14)


def measure(xy, image, ok, variance, width, d2):
    arrays = {}
    common_good = np.ones(len(d2), dtype=bool)
    for mode in ("nearest", "bilinear"):
        indices, weights = support(xy, width, mode)
        active = weights > 0
        common_good &= np.all(ok[indices] | ~active, axis=1)
        values = np.sum(np.where(ok[indices] & active, weights * image[indices], 0), axis=1)
        arrays[mode] = indices, weights, values
    ring_lo, ring_hi = cfg["annulus"]
    ann = (d2 >= ring_lo**2) & (d2 <= ring_hi**2)
    ring = ann & common_good
    core = d2 <= max(cfg["radii"])**2
    if not common_good[core].all() or ring.sum() < .9*ann.sum():
        return None
    selected_ring = ring.copy()
    for _, _, values in arrays.values():
        median = np.median(values[ring])
        spread = scale(values[ring])
        if spread <= 0 or np.any(np.abs(values[core] - median) > plan["blankMaxCorePixelMad"]*spread):
            return None
        selected_ring &= np.abs(values - median) <= 4*spread
    nsky = selected_ring.sum()
    if nsky < .85*ann.sum():
        return None
    output = {}
    for radius in cfg["radii"]:
        mask = d2 <= radius**2
        relevant = mask | selected_ring
        coefficients = np.where(mask[relevant], 1, -mask.sum()/nsky)
        cells = {}
        for mode, (indices, weights, values) in arrays.items():
            f = float(coefficients @ values[relevant])
            diagonal, upstream = uncertainty(indices[relevant], weights[relevant], variance, coefficients)
            if diagonal <= 0 or upstream <= 0:
                raise ValueError("Variance is nonpositive")
            cells[mode] = (f / np.sqrt(diagonal), f / np.sqrt(upstream), np.sqrt(upstream/diagonal))
        output[radius] = cells
    return output


def metrics(fold):
    diagonal, projected, ratio = np.array(fold).T
    return {
        "count": len(fold), "diagonalRobustScale": scale(diagonal), "composedRobustScale": scale(projected),
        "medianComposedOverDiagonalSigma": float(np.median(ratio)),
        "composedOverDiagonalSigmaP05P95": np.quantile(ratio, [.05, .95]).tolist(),
        "diagonalWithinOneSigma": float(np.mean(np.abs(diagonal) <= 1)),
        "composedWithinOneSigma": float(np.mean(np.abs(projected) <= 1)),
    }


check_formula()
rows = []
outer_radius = cfg["annulus"][1]
yy, xx = np.mgrid[-outer_radius:outer_radius+1, -outer_radius:outer_radius+1]
d2 = (xx**2 + yy**2).ravel()
keep = (d2 <= max(cfg["radii"])**2) | ((d2 >= cfg["annulus"][0]**2) & (d2 <= outer_radius**2))
offsets = np.stack((xx.ravel()[keep], yy.ravel()[keep]), axis=1)
d2 = d2[keep]
step, margin = plan["gridStep"], cfg["centralMargin"]
for pair in pairs:
    ref, tgt = pair["referenceVisit"], pair["targetVisit"]
    reference, rwcs = namespace["load"](ref, sources[ref], maps[ref])
    h, w = reference["sci"].shape
    del reference
    target, twcs = namespace["load"](tgt, sources[tgt], maps[tgt])
    image, dq, weight = (target[k].ravel() for k in ("sci", "dq", "weight"))
    ok = np.isfinite(image) & (dq == 0) & np.isfinite(weight) & (weight > 0)
    variance = np.divide(1, weight, out=np.zeros_like(weight), where=ok)
    image = np.where(ok, image, 0)
    px, py = np.meshgrid(np.arange(margin, w-margin, step), np.arange(margin, h-margin, step))
    centers = np.stack((px.ravel(), py.ravel()), axis=1)
    mapped = twcs.all_world2pix(rwcs.all_pix2world(centers, 0), 0, quiet=True)
    # This first filter only avoids transforming patches obviously off the chip.
    near = np.all(np.isfinite(mapped), axis=1)
    near &= (mapped[:, 0] > outer_radius + 1) & (mapped[:, 0] < w-outer_radius-2)
    near &= (mapped[:, 1] > outer_radius + 1) & (mapped[:, 1] < h-outer_radius-2)
    accum = ({r: {"nearest": [], "bilinear": []} for r in cfg["radii"]},
             {r: {"nearest": [], "bilinear": []} for r in cfg["radii"]})
    for x, y in centers[near]:
        patch = offsets + [x, y]
        xy = twcs.all_world2pix(rwcs.all_pix2world(patch, 0), 0, quiet=True)
        if (not np.all(np.isfinite(xy)) or np.any(xy < 0)
                or np.any(xy[:, 0] >= w-1) or np.any(xy[:, 1] >= h-1)):
            continue
        result = measure(xy, image, ok, variance, w, d2)
        if result is None:
            continue
        fold = y // cfg["splitStripeRows"] % 2
        for radius, cells in result.items():
            for mode, row in cells.items():
                accum[fold][radius][mode].append(row)
    report = {}
    for radius in cfg["radii"]:
        report[radius] = {}
        for mode in ("nearest", "bilinear"):
            train, held = (fold[radius][mode] for fold in accum)
            if min(len(train), len(held)) < plan["minimumBlankPerFold"]:
                raise ValueError(f"Insufficient paired controls: {ref} {radius} {len(train)} {len(held)}")
            first, last = metrics(train), metrics(held)
            first_scale, last_scale = (m["composedRobustScale"] for m in (first, last))
            report[radius][mode] = {
                "train": first, "held": last, "heldToTrainComposedScale": last_scale/first_scale,
                "heldComposedWithinTolerance": abs(last_scale - 1) <= plan["scaleTolerance"],
            }
    rows.append({"proposal": pair["proposal"], "reference": ref, "target": tgt, "apertures": report})
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
                  "exactSyntheticControls": True, "pairs": rows,
                  "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True, allow_nan=False))
