from hashlib import sha256
import json
import math
from pathlib import Path

here = Path(__file__).parent
base = here.parent / "BKL046-DECam-S12-covarianza-nativa-v561"
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


name = base / "verifica.py"
code = read(name, plan["nativeCodeSha256"]).decode()
read(base / "protocollo.json", plan["nativePlanSha256"])
previous = json.loads(read(base / "riscontro.json", plan["nativeResultSha256"]))
prefix, marker, _ = code.partition("\ncheck_autocorrelation()\n")
if not marker:
    raise ValueError("Missing native covariance driver boundary")
s = {"__file__": str(name)}
exec(compile(prefix, str(name), "exec"), s)
s["check_autocorrelation"]()
np, cfg, scale = s["np"], s["cfg"], s["scale"]
aperture, pixels, radii = s["aperture"], s["pixels"], s["radii"]
tile_size, lag, lagv = s["tile_size"], s["lag"], s["lagv"]
margin, stripe = s["margin"], s["stripe"]
blank_clip = s["s"]["plan"]["blankMaxCorePixelMad"]
autocorrelation = s["autocorrelation"]
outer = cfg["annulus"][1]
yy, xx = np.mgrid[-outer:outer+1, -outer:outer+1]
design = np.stack((np.ones_like(xx), xx/outer, yy/outer), axis=-1)


def fit_kernel(frame):
    h, w = frame["sci"].shape
    summed = np.zeros((2*lag+1, 2*lag+1))
    count, valid_count = 0, 0
    controls = {r: [] for r in radii}
    for y in range(margin+tile_size//2, h-margin, tile_size):
        if y//stripe % 2:
            continue
        if (y-outer)//stripe != (y+outer)//stripe:
            raise ValueError("Training aperture crosses a stripe")
        for x in range(margin+tile_size//2, w-margin, tile_size):
            point = (x, y)
            measured = aperture(frame, point)
            if measured is None:
                continue
            d2, image, weight, ring, med, spread = pixels(frame, point)
            core = d2 <= max(radii)**2
            if np.any(np.abs(image[core]-med) > blank_clip*spread):
                continue
            ring &= np.abs(image - med) <= 4*spread
            keep = core | ring
            beta = np.linalg.lstsq(design[keep], image[keep], rcond=None)[0]
            residual = image[keep] - design[keep] @ beta
            z = np.zeros_like(image)
            z[keep] = (residual-np.mean(residual)) * np.sqrt(weight[keep])
            summed += autocorrelation(z)
            count += 1
            valid_count += int(keep.sum())
            for r, (flux, official) in measured.items():
                controls[r].append(flux / np.sqrt(official))
    if count < plan["minimumTraining"]:
        raise ValueError("Insufficient independent training apertures")
    gamma = summed / valid_count
    variants = {}
    for maxlag in s["plan"]["lagRadii"]:
        taper = np.maximum(1 - np.abs(lagv)/(maxlag+1), 0)
        variants[maxlag] = gamma * taper[:, None] * taper[None, :]
    return gamma, variants, count, valid_count, {r: scale(v) for r, v in controls.items()}


rows = {}
inputs = s["s"]
for visit, record in sorted(inputs["sources"].items()):
    frame, _ = s["load"](visit, record, inputs["maps"][visit])
    gamma, variants, n, pixels_used, scalar = fit_kernel(frame)
    marginal = float(gamma[lag, lag])
    held = s["held_metrics"](frame, gamma, variants)
    for r, cell in held.items():
        control = cell["models"]["diagonalOfficial"]["dispersion"]
        old = previous["visits"][visit]["held"][str(r)]
        if cell["count"] != old["count"] or not math.isclose(control, old["models"]["diagonalOfficial"]["dispersion"], rel_tol=1e-12):
            raise ValueError("Held control differs from v561")
        ratio = control / scalar[r]
        cell["apertureScalarControl"] = {"trainDispersion": scalar[r], "dispersion": ratio,
                                         "withinTolerance": abs(ratio - 1) <= s["plan"]["tolerance"]}
    rows[visit] = {
        "trainApertures": n, "trainPixels": pixels_used,
        "marginalVarianceRelativeToOfficial": marginal,
        "adjacentXCorrelation": float(gamma[lag, lag+1] / marginal),
        "adjacentYCorrelation": float(gamma[lag+1, lag] / marginal),
        "kernels": {str(k): v[lag-k:lag+k+1, lag-k:lag+k+1].tolist() for k, v in variants.items()},
        "held": held,
    }
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
                  "exactSyntheticControls": True, "v561HeldCohortVerified": True, "visits": rows,
                  "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True, allow_nan=False))
