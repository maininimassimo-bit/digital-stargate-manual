from hashlib import sha256
import json
import math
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
original = json.loads(read(base / "riscontro.json", plan["baselineResultSha256"]))
prefix, marker, _ = code.partition("\nsources = ")
if not marker:
    raise ValueError("Missing original driver boundary")
namespace = {"__file__": str(base / "verifica.py")}
exec(compile(prefix, str(base / "verifica.py"), "exec"), namespace)
np = namespace["np"]
cfg = namespace["plan"]
aperture, scale = namespace["aperture"], namespace["scale"]
sources = json.loads(read(namespace["science"] / "acquisizione.json", cfg["acquisitionSha256"]))["visits"]
maps = json.loads(read(namespace["weight"] / "acquisizione.json", cfg["weightSha256"]))["visits"]
pairs_file = here.parent / "BKL046-DECam-bordi-holdout-NOIRLab-v518/selezione.json"
pairs = json.loads(read(pairs_file, cfg["selectionSha256"]))["selected"]


def pixels(frame, xy):
    x, y = xy
    inner, outer = cfg["annulus"]
    i, j = int(np.floor(y)), int(np.floor(x))
    cut = (slice(i-outer, i+outer+1), slice(j-outer, j+outer+1))
    yy, xx = np.ogrid[i-outer:i+outer+1, j-outer:j+outer+1]
    d2 = (xx - x)**2 + (yy - y)**2
    image, dq, weight = (frame[key][cut] for key in ("sci", "dq", "weight"))
    valid = np.isfinite(image) & (dq == 0) & np.isfinite(weight) & (weight > 0)
    ring = valid & (d2 >= inner**2) & (d2 <= outer**2)
    reference = image[ring]
    return d2, image, weight, ring, np.median(reference), scale(reference)


def blank_scales(frame):
    h, w = frame["sci"].shape
    folds = ({r: [] for r in cfg["radii"]}, {r: [] for r in cfg["radii"]})
    step, margin = plan["blankGridSpacing"], cfg["centralMargin"]
    for y in range(margin, h-margin, step):
        for x in range(margin, w-margin, step):
            xy = (x, y)
            measured = aperture(frame, xy)
            if measured is None:
                continue
            d2, image, _, _, median, spread = pixels(frame, xy)
            core = d2 <= max(cfg["radii"])**2
            if np.any(np.abs(image[core] - median) > plan["blankMaxCorePixelMad"] * spread):
                continue
            for radius, (flux, variance) in measured.items():
                folds[y // cfg["splitStripeRows"] % 2][radius].append(flux / np.sqrt(variance))
    result = {}
    for r in cfg["radii"]:
        train, held = (np.array(f[r]) for f in folds)
        if min(len(train), len(held)) < plan["minimumBlankPerFold"]:
            raise ValueError("Insufficient independent blank controls")
        train_scale, held_scale = map(scale, (train, held))
        result[r] = {"train": len(train), "held": len(held),
                     "trainScale": train_scale, "heldScale": held_scale,
                     "heldOverTrain": held_scale / train_scale}
    return result


def background(frame, xy, measured):
    d2, image, weight, ring, med, spread = pixels(frame, xy)
    selected = ring & (np.abs(image - med) <= 4*spread)
    ring_var = 1 / weight[selected]
    sky_mean_var = float(ring_var.sum()) / len(ring_var)**2
    local = float(np.median(ring_var))
    return {r: min(variance, n*local + n*n*sky_mean_var)
            for r, (_, variance) in measured.items() if (n := np.count_nonzero(d2 <= r*r))}


def metrics(delta, variance):
    normalized = delta / np.sqrt(variance)
    spread = scale(normalized)
    return {"standardizedMad": spread, "withinOneSigma": float(np.mean(np.abs(normalized) <= 1)),
            "withinTolerance": abs(spread - 1) <= cfg["scaleTolerance"]}


rows = []
for pair, prior in zip(pairs, original["pairs"], strict=True):
    ref, tgt = pair["referenceVisit"], pair["targetVisit"]
    if (ref, tgt) != (prior["reference"], prior["target"]):
        raise ValueError("Frozen visits differ")
    a, awcs = namespace["load"](ref, sources[ref], maps[ref])
    b, bwcs = namespace["load"](tgt, sources[tgt], maps[tgt])
    sa, sb = blank_scales(a), blank_scales(b)
    detected, _ = namespace["bright_peaks"](a)
    points = detected[namespace["isolated"](detected, cfg["isolationRadius"])]
    mapped = bwcs.all_world2pix(awcs.all_pix2world(points.astype(np.float64), 0), 0, quiet=True)
    records = {r: [[], []] for r in cfg["radii"]}
    for p, q in zip(points, mapped, strict=True):
        f, g = aperture(a, p), aperture(b, q)
        if f is None or g is None or f[8][0] / np.sqrt(f[8][1]) < cfg["minimumReferenceSignalToDiagonalNoise"]:
            continue
        fold = int(p[1] // cfg["splitStripeRows"]) % 2
        bg_a, bg_b = background(a, p, f), background(b, q, g)
        for r in cfg["radii"]:
            records[r][fold].append((*f[r], *g[r], bg_a[r], bg_b[r]))
    results = {}
    for r, (train, held) in records.items():
        expected = prior["apertures"][str(r)]
        if (len(train), len(held)) != (expected["train"], expected["held"]):
            raise ValueError("v556 cohort differs")
        train = np.array(train)
        fa, va, fb, vb, bga, bgb = np.array(held).T
        k = float(np.median(train[:, 2] / train[:, 0]))
        delta = fb - k*fa
        base = vb + k*k*va
        ma, mb = (s[r]["trainScale"]**2 for s in (sa, sb))
        controls = metrics(delta, base)
        if not math.isclose(controls["standardizedMad"], expected["heldStandardizedMad"], rel_tol=1e-12):
            raise ValueError("v556 dispersion differs")
        added = (mb-1)*bgb + k*k*(ma-1)*bga
        results[r] = {"heldSources": len(held), "officialDiagonal": controls,
                      "fullVarianceScaled": metrics(delta, mb*vb + k*k*ma*va),
                      "backgroundExcessOnly": metrics(delta, base + added),
                      "medianEstimatedBackgroundFraction": float(np.median((bgb + k*k*bga) / base))}
    rows.append({"proposal": pair["proposal"], "referenceVisit": ref, "targetVisit": tgt,
                 "referenceBlank": sa, "targetBlank": sb, "sources": results})
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
                  "pairs": rows, "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True, allow_nan=False))
