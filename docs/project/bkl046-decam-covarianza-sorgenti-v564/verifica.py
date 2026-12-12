from hashlib import sha256
import json
import math
from pathlib import Path

here = Path(__file__).parent
base = here.parent / "BKL046-DECam-S12-covarianza-interprogramma-v563"
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


name = base / "verifica.py"
code = read(name, plan["transferCodeSha256"]).decode()
read(base / "protocollo.json", plan["transferPlanSha256"])
historical = json.loads(read(base / "riscontro.json", plan["transferResultSha256"]))["visits"]
prefix, marker, _ = code.partition("\nrows = {}\n")
if not marker:
    raise ValueError("Missing between-program driver boundary")
s = {"__file__": str(name)}
exec(compile(prefix, str(name), "exec"), s)
np, native, blank = s["np"], s["s"], s["inputs"]
cfg, aperture, pixels = blank["cfg"], blank["aperture"], blank["pixels"]
load, scale, baseline = native["load"], blank["scale"], blank["original"]
radii = cfg["radii"]
lag = plan["lag"]
if lag != native["lag"]:
    raise ValueError("Unexpected kernel support")


def predict(frame, point, measured, kernel, scalar):
    d2, image, weight, ring, med, spread = pixels(frame, point)
    ring &= np.abs(image - med) <= 4*spread
    nsky = ring.sum()
    ring_var = 1 / weight[ring]
    median_ring_var = float(np.median(ring_var))
    results = {}
    for r, (flux, official) in measured.items():
        core = d2 <= r*r
        n = core.sum()
        factors = np.zeros_like(image)
        full = np.zeros_like(image)
        background = np.zeros_like(image)
        factors[core], factors[ring] = 1, -n/nsky
        full[core], full[ring] = 1/weight[core], ring_var
        background[core] = np.minimum(full[core], median_ring_var)
        background[ring] = ring_var
        up = native["autocorrelation"](factors * np.sqrt(full))
        bg = native["autocorrelation"](factors * np.sqrt(background))
        np.testing.assert_allclose(up[lag, lag], official, rtol=1e-12, atol=0)
        all_corr = float(np.sum(up * kernel))
        bg_corr = official - bg[lag, lag] + float(np.sum(bg * kernel))
        bg_scalar = official + (scalar[r]**2 - 1) * bg[lag, lag]
        if min(all_corr, bg_corr, bg_scalar) <= 0 or not np.isfinite((all_corr, bg_corr, bg_scalar)).all():
            raise ValueError("Invalid propagated variance")
        results[r] = (flux, official, all_corr, bg_corr, bg_scalar, bg[lag, lag])
    return results


def describe(delta, variance, tolerance):
    z = delta / np.sqrt(variance)
    dispersion = scale(z)
    return {"standardizedMad": dispersion, "withinOneSigma": float(np.mean(np.abs(z) <= 1)),
            "withinTolerance": abs(dispersion-1) <= tolerance}


rows = []
for pair, prior in zip(s["pairs"], baseline["pairs"], strict=True):
    ref, tgt = pair["referenceVisit"], pair["targetVisit"]
    if (ref, tgt) != (prior["reference"], prior["target"]):
        raise ValueError("Frozen cohort differs")
    foreign = sorted(s["union"] - s["groups"][pair["proposal"]])
    if any(historical[v]["trainingVisits"] != foreign for v in (ref, tgt)):
        raise ValueError("Whole program exclusion differs")
    kernel = s["train"](foreign)[lag]
    scalar = {r: historical[ref]["held"][str(r)]["foreignApertureScalarControl"]["trainDispersion"]
              for r in radii}
    a, awcs = load(ref, blank["sources"][ref], blank["maps"][ref])
    b, bwcs = load(tgt, blank["sources"][tgt], blank["maps"][tgt])
    lib = blank["namespace"]
    detected, _ = lib["bright_peaks"](a)
    points = detected[lib["isolated"](detected, cfg["isolationRadius"])]
    mapped = bwcs.all_world2pix(awcs.all_pix2world(points.astype(np.float64), 0), 0, quiet=True)
    records = {r: [[], []] for r in radii}
    for p, q in zip(points, mapped, strict=True):
        f, g = aperture(a, p), aperture(b, q)
        if f is None or g is None or f[8][0] / np.sqrt(f[8][1]) < cfg["minimumReferenceSignalToDiagonalNoise"]:
            continue
        fold = int(p[1] // cfg["splitStripeRows"]) % 2
        fa, fb = predict(a, p, f, kernel, scalar), predict(b, q, g, kernel, scalar)
        for r in radii:
            records[r][fold].append((fa[r], fb[r]))
    measures = {}
    for r, (train, test) in records.items():
        expected = prior["apertures"][str(r)]
        if (len(train), len(test)) != (expected["train"], expected["held"]):
            raise ValueError("v556 cohort differs")
        train, test = map(np.array, (train, test))
        k = float(np.median(train[:, 1, 0]/train[:, 0, 0]))
        delta = test[:, 1, 0] - k*test[:, 0, 0]
        vv = test[:, 1, 1:] + k*k*test[:, 0, 1:]
        names = ("officialDiagonal", "foreignKernelFullVariance", "foreignKernelBackgroundOnly",
                 "foreignScalarBackgroundOnly")
        cases = {label: describe(delta, vv[:, i], cfg["scaleTolerance"]) for i, label in enumerate(names)}
        if not math.isclose(cases[names[0]]["standardizedMad"], expected["heldStandardizedMad"], rel_tol=1e-12):
            raise ValueError("v556 dispersion differs")
        measures[r] = {"held": len(test), "relativeThroughput": k, "models": cases,
                       "medianBackgroundShare": float(np.median(vv[:, -1]/vv[:, 0]))}
    rows.append({"proposal": pair["proposal"], "trainingVisits": foreign, "apertures": measures})
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
                  "v556HeldCohortVerified": True, "pairs": rows, "nativeStarted": False,
                  "scientificClosure": False}, indent=2, sort_keys=True, allow_nan=False))
