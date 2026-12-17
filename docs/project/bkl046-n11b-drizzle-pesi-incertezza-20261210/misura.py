"""Propagate the ACS input ERR through the sign-sensitive Drizzle contrasts."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / "BKL046-N11B-Drizzle-Peso-Relativo-20261210"
CURVES = "d1e2ae69633d40c7aae991d1ee0a7c2a990df2b3aef49f2382f393784344ce27"
DRIVER = "5425ef222d8c5ecbdab94f1ac2cb9a0ff7319c0998e61798e956a41bea0bbd48"
BASELINE = "dba633e9d6b6438975d5051fafbe60b7f800dfeaceb3d7943deff3d2568d08de"
DRAWS = 64


def pinned(file, expected):
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Frozen file differs: {file.name}")
    return raw


def accelerated_profile(np, common, scale, phase):
    y, x = np.mgrid[-27:28, -27:28]
    x, y = (x - phase) * scale, (y - phase) * scale
    radius = np.hypot(x, y)
    if not common[radius <= .28].all():
        raise ValueError("Selected output lacks complete core support")
    annulus = (radius >= .30) & (radius <= .50) & common
    if int(annulus.sum()) < 30:
        raise ValueError("Selected output lacks background support")
    basis = np.stack([np.ones_like(x), x, y], axis=-1)
    keep = (radius <= .25 + .045 + scale / np.sqrt(2) + 1e-12) & common
    position = np.stack([x[keep], y[keep]], axis=-1)
    grid = ((np.arange(24) + .5) / 24 - .5) * scale
    dy, dx = np.meshgrid(grid, grid)
    points = position[:, None, :] + np.stack([dx.ravel(), dy.ravel()], axis=-1)[None, :, :]

    def profile(image):
        coeff = np.linalg.lstsq(basis[annulus], image[annulus], rcond=None)[0]
        signal = image - basis @ coeff
        inner = np.where((radius <= .1375) & common, np.maximum(signal, 0), 0)
        if inner.sum() <= 0:
            return np.nan
        center = np.array([(inner * x).sum(), (inner * y).sum()]) / inner.sum()
        if np.linalg.norm(center) > .045 or not common[np.hypot(x - center[0], y - center[1]) <= .28].all():
            return np.nan
        distances = np.sum((points - center) ** 2, axis=-1)
        flux = signal[keep]
        core = np.sum(flux * (distances <= .10 ** 2).mean(axis=-1))
        total = np.sum(flux * (distances <= .25 ** 2).mean(axis=-1))
        return core / total if total > 0 else np.nan
    return profile


def weighted(np, frames, normalization, factor):
    projected, noise = [], []
    for index, frame in enumerate(frames):
        sigma = frame["rateSigma"]
        usable = (frame["weights"] > 0) & np.isfinite(sigma) & (sigma > 0)
        weight = np.zeros_like(sigma, dtype="float32")
        weight[usable] = (normalization / sigma[usable]) ** 2
        if index == 0:
            weight *= factor
        projected.append(dict(frame, weights=weight))
        noise.append(np.where(usable, sigma * frame["exposure"], 0))
    return projected, noise


def visit_draws(np, frames, factor, normalization, common, settings, coadd, profile, fast, seed):
    weighted_frames, sigma = weighted(np, frames, normalization, factor)
    observed, support, ctx = coadd(weighted_frames, *settings)
    scale, _, _, phase = settings
    nominal, refusal = profile(observed, np.where(common, support, 0), scale, phase)
    central = fast(observed)
    if refusal or abs(central - nominal[1]) > 1e-12:
        raise ValueError("Accelerated aperture differs from frozen measurement")
    rng = np.random.default_rng(seed)
    projections = []
    for _ in range(DRAWS):
        noisy = [dict(frame, science=(frame["science"] + rng.standard_normal(error.shape) * error).astype("float32"))
                 for frame, error in zip(weighted_frames, sigma, strict=True)]
        image, weight, context = coadd(noisy, *settings)
        if not (np.array_equal(context, ctx) and np.array_equal(weight, support)):
            raise ValueError("Noise altered coaddition geometry")
        projections.append(image)
    spread = np.zeros_like(observed, dtype="float64")
    spread[common] = np.std(np.stack(projections)[:, common], axis=0, ddof=1, dtype="float64")
    diagonal = np.random.default_rng(seed ^ 0xD161)
    return central, {
        "projected": np.array([fast(image) for image in projections]),
        "outputDiagonal": np.array([fast(observed + spread * diagonal.standard_normal(spread.shape))
                                    for _ in range(DRAWS)]),
    }


def report_draws(np, values):
    good = values[np.isfinite(values)]
    return {"valid": int(good.size), "rejected": int(values.size - good.size),
            "p05": float(np.quantile(good, .05)), "p95": float(np.quantile(good, .95)),
            "std": float(np.std(good, ddof=1))}


def main():
    base, runtime, engine, archive, output = map(Path, sys.argv[1:])
    previous = json.loads(pinned(PRIOR / "riscontro-0.json", CURVES))
    indexed = {tuple(row["key"]): row["modes"]["inverseVariance"]["grid"] for row in previous["rows"]}
    selected_cases = {tuple(row) for row in previous["summary"]["inverseVariance"]["independentFactors"]
                      ["configurationsWithSignChange"]}
    if len(selected_cases) != 8:
        raise ValueError("The frozen cohort must contain eight configurations")
    driver = base / "BKL046-N11B-Drizzle-Pesi-ERR-20261207"
    code = pinned(driver / "verifica.py", DRIVER).decode()
    reference = json.loads(pinned(driver / "riscontro.json", BASELINE))
    hook = '        for policy in ("oneOrMorePerVisit","bothPerVisit"):'
    if code.count(hook) != 1:
        raise ValueError("Frozen weights interface differs")
    rows = []

    def audit(np, source, band, selected, scale, pixfrac, align, phase, coadd, profile, normalization, modes):
        key = (source, band, scale, pixfrac, align, phase)
        if key not in selected_cases:
            return
        common = np.logical_and.reduce([(ctx == 3) & (wht > 0) & np.isfinite(img)
                                       for visits in modes.values() for img, wht, ctx in visits])
        fast = accelerated_profile(np, common, scale, phase)
        curve = indexed[key]
        nominal, = [item for item in curve if item["weightFactors"] == [1, 1]]
        reversed_cases = [item for item in curve if (item["deltaPp"] > 0) != (nominal["deltaPp"] > 0)]
        sensitive = min(reversed_cases, key=lambda row: (-abs(row["deltaPp"]), row["weightFactors"]))
        seed = int(sha256(json.dumps(key).encode()).hexdigest()[:16], 16)
        output = {"key": list(key)}
        contrasts = {}
        for label, choice in (("nominal", nominal), ("reversed", sensitive)):
            result = [visit_draws(np, frames, factor, normalization, common, (scale, pixfrac, align, phase),
                                  coadd, profile, fast, seed + index)
                      for index, (frames, factor) in enumerate(zip(selected.values(), choice["weightFactors"], strict=True))]
            central = float(100 * (result[1][0] - result[0][0]))
            if abs(central - choice["deltaPp"]) > 1e-10:
                raise ValueError("Frozen weighted contrast differs")
            contrasts[label] = {name: 100 * (result[1][1][name] - result[0][1][name])
                                for name in ("projected", "outputDiagonal")}
            output[label] = {**choice, **{name: report_draws(np, values)
                                                 for name, values in contrasts[label].items()}}
        valid = np.isfinite(contrasts["nominal"]["projected"]) & np.isfinite(contrasts["reversed"]["projected"])
        first = contrasts["nominal"]["projected"][valid]
        second = contrasts["reversed"]["projected"][valid]
        output["projectedPaired"] = {"valid": int(valid.sum()), "signReversed": int(((first > 0) != (second > 0)).sum()),
                                    "changePp": report_draws(np, second - first)}
        rows.append(output)

    env = {"__name__": "frozen_err_replay", "audit_noise": audit}
    insert = ("        audit_noise(np,source,band,selected,scale,pixfrac,alignment,phase,coadd,profile,normalization,modes)\n")
    exec(compile(code.replace(hook, insert + hook), str(driver / "verifica.py"), "exec"), env)
    if env["main"](base, runtime, engine, archive, driver / "protocollo.json") != reference or len(rows) != 8:
        raise ValueError("Frozen ERR result did not reproduce")
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump({"schema": "BKL046_N11B_DRIZZLE_RELATIVE_WEIGHTS_NOISE_V1", "frozenCurvesSha256": CURVES,
                   "baselineSha256": BASELINE, "draws": DRAWS, "cases": rows, "nativeExecutions": 0,
                   "scientificClosures": 0}, out, indent=2, sort_keys=True, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
