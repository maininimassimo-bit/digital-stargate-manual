from hashlib import sha256
import json
from pathlib import Path

here = Path(__file__).parent
base = here.parent / "BKL046-DECam-S12-covarianza-ricampionata-v559"
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


name = base / "verifica.py"
code = read(name, plan["resamplingCodeSha256"]).decode()
read(base / "protocollo.json", plan["resamplingPlanSha256"])
prefix, marker, _ = code.partition("\ncheck_formula()\n")
if not marker:
    raise ValueError("Missing resampling driver boundary")
s = {"__file__": str(name)}
exec(compile(prefix, str(name), "exec"), s)
s["check_formula"]()
np, cfg, scale = s["np"], s["cfg"], s["scale"]
library, sources, maps = s["namespace"], s["sources"], s["maps"]
aperture, load = library["aperture"], library["load"]


def project(points, ref_wcs, target_wcs):
    return target_wcs.all_world2pix(ref_wcs.all_pix2world(points, 0), 0, quiet=True)


def projected_support(patch, ref_wcs, target_wcs):
    displacements = np.array([[0, 0], [.5, 0], [-.5, 0], [0, .5], [0, -.5]])
    points = patch[None, :, :] + displacements[:, None, :]
    center, xp, xm, yp, ym = project(points.reshape(-1, 2), ref_wcs, target_wcs).reshape(points.shape)
    dx, dy = xp-xm, yp-ym
    area = np.abs(dx[:, 0]*dy[:, 1] - dx[:, 1]*dy[:, 0])
    return center, area


def resampled(frame, width, height, patch, ref_wcs, target_wcs, d2):
    target_xy, area = projected_support(patch, ref_wcs, target_wcs)
    ok, image, variance = frame
    if (not np.all(np.isfinite(target_xy)) or not np.all(np.isfinite(area))
            or np.any(target_xy < 0) or np.any(target_xy[:, 0] >= width-1)
            or np.any(target_xy[:, 1] >= height-1)):
        return None
    if np.max(np.abs(area-1)) > plan["maxAreaRatioDeviation"]:
        raise ValueError("Unexpected local pixel-area scale")
    ids, weights = s["support"](target_xy, width, "bilinear")
    valid = np.all(ok[ids] | (weights == 0), axis=1)
    weights *= area[:, None]
    values = np.sum(weights * image[ids], axis=1)
    annulus = (d2 >= cfg["annulus"][0]**2) & (d2 <= cfg["annulus"][1]**2)
    ring = valid & annulus
    if ring.sum() < .9*annulus.sum():
        return None
    med, spread = np.median(values[ring]), scale(values[ring])
    if not np.isfinite(spread) or spread <= 0:
        return None
    ring &= np.abs(values - med) <= 4*spread
    nsky = ring.sum()
    if nsky < .85*annulus.sum():
        return None
    result = {}
    for radius in cfg["radii"]:
        mask = d2 <= radius**2
        if not valid[mask].all():
            return None
        keep = mask | ring
        coefficients = np.where(mask[keep], 1, -mask.sum()/nsky)
        flux = float(coefficients @ values[keep])
        diag, composed = s["uncertainty"](ids[keep], weights[keep], variance, coefficients)
        if min(diag, composed) <= 0:
            raise ValueError("Nonpositive target variance")
        result[radius] = (flux, diag, composed)
    return result, [float(area.min()), float(area.max())]


def metrics(flux, variance, ref_flux):
    z = flux / np.sqrt(variance)
    spread = scale(z)
    return {"standardizedMad": spread, "withinOneSigma": float(np.mean(np.abs(z) <= 1)),
            "relativeAbsoluteResidualP95": float(np.quantile(np.abs(flux/ref_flux), .95)),
            "withinTolerance": abs(spread - 1) <= cfg["scaleTolerance"]}


rows = []
radius = cfg["annulus"][1]
yy, xx = np.mgrid[-radius:radius+1, -radius:radius+1]
d2 = (xx**2 + yy**2).ravel()
keep = (d2 <= max(cfg["radii"])**2) | ((d2 >= cfg["annulus"][0]**2) & (d2 <= radius**2))
offsets = np.stack((xx.ravel()[keep], yy.ravel()[keep]), axis=1)
d2 = d2[keep]
for pair in s["pairs"]:
    ref, tgt = pair["referenceVisit"], pair["targetVisit"]
    a, awcs = load(ref, sources[ref], maps[ref])
    b, bwcs = load(tgt, sources[tgt], maps[tgt])
    h, w = b["sci"].shape
    bad, flags, iv = (b[k].ravel() for k in ("sci", "dq", "weight"))
    good = np.isfinite(bad) & (flags == 0) & np.isfinite(iv) & (iv > 0)
    frame = (good, np.where(good, bad, 0), np.divide(1, iv, out=np.zeros_like(iv), where=good))
    detected, _ = library["bright_peaks"](a)
    points = detected[library["isolated"](detected, cfg["isolationRadius"])]
    mapped = project(points, awcs, bwcs)
    native_counts = [0, 0]
    groups = {r: [[], []] for r in cfg["radii"]}
    held_area = []
    for p, q in zip(points, mapped, strict=True):
        f, g = aperture(a, p), aperture(b, q)
        if f is None or g is None or f[8][0] / np.sqrt(f[8][1]) < cfg["minimumReferenceSignalToDiagonalNoise"]:
            continue
        fold = int(p[1] // cfg["splitStripeRows"]) % 2
        native_counts[fold] += 1
        detail = resampled(frame, w, h, p + offsets, awcs, bwcs, d2)
        if detail is None:
            continue
        result, area = detail
        if fold == 1:
            held_area.append(area)
        for r in cfg["radii"]:
            groups[r][fold].append((*f[r], *g[r], *result[r]))
    results = {}
    for r, (train, test) in groups.items():
        if min(len(train), len(test)) < plan["minimumFold"]:
            raise ValueError("Insufficient common sources")
        train, test = map(np.array, (train, test))
        fa, va, fb, vb, fc, vc, vd = test.T
        native_gain = float(np.median(train[:, 2]/train[:, 0]))
        resampled_gain = float(np.median(train[:, 4]/train[:, 0]))
        raw_residual = fb - native_gain*fa
        interp_residual = fc - resampled_gain*fa
        vref = resampled_gain**2 * va
        results[r] = {
            "train": len(train), "held": len(test),
            "nativeScale": native_gain, "resampledScale": resampled_gain,
            "native": metrics(raw_residual, native_gain**2 * va + vb, native_gain*fa),
            "outputDiagonal": metrics(interp_residual, vref + vc, resampled_gain*fa),
            "upstreamComposed": metrics(interp_residual, vref + vd, resampled_gain*fa),
            "medianTotalSigmaComposedOverDiagonal": float(np.median(np.sqrt((vref+vd)/(vref+vc)))),
            "medianTargetSigmaComposedOverDiagonal": float(np.median(np.sqrt(vd/vc))),
        }
    rows.append({"proposal": pair["proposal"], "reference": ref, "target": tgt,
                 "nativeCounts": native_counts, "heldLocalAreaRange": [min(x[0] for x in held_area), max(x[1] for x in held_area)],
                 "apertures": results})
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
                  "exactSyntheticControls": True, "pairs": rows,
                  "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True, allow_nan=False))
