from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits

HERE = Path(__file__).parent
ROOT = HERE.parent
SCIENCE = ROOT / "BKL046-DECam-bordi-holdout-FITS-v519"
WEIGHT = ROOT / "BKL046-DECam-S12-pesi-ufficiali-v554"
APERTURE = ROOT / "BKL046-DECam-S12-rumore-scienza-v553"
MAD = 1.482602218505602
plan_bytes = (HERE / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def scale(values):
    return float(MAD * np.median(np.abs(values - np.median(values))))


def sums(image, side):
    n = image.shape[0]
    return image.reshape(n // side, side, n // side, side, *image.shape[2:]).sum(axis=(1, 3))


def predicted_variance(design, pixel_variance, fit, side):
    x = design[fit]
    gram_inv = np.linalg.inv(x.T @ x)
    fit_cov = gram_inv @ (x.T @ (x * pixel_variance[fit, None])) @ gram_inv
    aperture_x = sums(design, side)
    cross = sums(design * np.where(fit, pixel_variance, 0)[:, :, None], side) @ gram_inv
    plain = sums(pixel_variance, side)
    projected = plain + np.sum((aperture_x @ fit_cov - 2*cross) * aperture_x, axis=-1)
    return plain, projected


def verify_projection():
    size = 8
    yy, xx = np.indices((size, size))
    design = np.stack((np.ones_like(xx), xx - xx.mean(), yy - yy.mean()), axis=-1)
    variance = (1 + xx + 2*yy).astype(np.float64)
    fit = np.ones((size, size), dtype=bool)
    fit[1, 2] = False
    x = design.reshape(-1, 3)
    weights = np.linalg.pinv(x[fit.ravel()])
    projection = np.eye(size**2)
    projection[:, fit.ravel()] -= x @ weights
    selector = (yy < 4) & (xx < 4)
    coeff = selector.ravel() @ projection
    exact = (coeff**2) @ variance.ravel()
    _, measured = predicted_variance(design, variance, fit, 4)
    np.testing.assert_allclose(measured[0, 0], exact, rtol=1e-12, atol=0)


def tile_samples(image, dq, weight, design, cfg):
    good = np.isfinite(image) & (dq == 0) & np.isfinite(weight) & (weight > 0)
    if good.mean() < cfg["minimumKeptFraction"]:
        return None
    keep = good.copy()
    for _ in range(2):
        fit = keep.copy()
        beta = np.linalg.lstsq(design[fit], image[fit], rcond=None)[0]
        resid = image - design @ beta
        valid = resid[fit]
        spread = scale(valid)
        if spread <= 0 or not np.isfinite(spread):
            return None
        keep &= np.abs(resid - np.median(valid)) <= cfg["pixelClipMad"] * spread
        if keep.mean() < cfg["minimumKeptFraction"]:
            return None
    pixel_var = np.divide(1, weight, out=np.zeros_like(weight), where=good)
    result = {}
    for side in cfg["apertureSides"]:
        accepted = sums(keep, side) == side**2
        flux = sums(resid, side)[accepted]
        plain, projected = predicted_variance(design, pixel_var, fit, side)
        raw, model = plain[accepted], projected[accepted]
        if np.any(~np.isfinite(model) | (model <= 0)):
            raise ValueError("Invalid propagated variance")
        result[side] = (flux / np.sqrt(raw), flux / np.sqrt(model), np.sqrt(model / raw))
    return result


def load(directory, record, cut, cfg, role):
    path = directory / record["file"]
    read(path, record["sha256"])
    with fits.open(path, memmap=False) as image:
        chip = image["S12"]
        if chip.data.shape != tuple(cfg["scienceShapeYX"]):
            raise ValueError("Unexpected detector shape")
        if role == "sci" and chip.header["DETSEC"] != cfg["scienceDetsec"]:
            raise ValueError("Unexpected science DETSEC")
        return chip.data[cut].astype(np.float64)


def describe(folds, tolerance):
    combined = [[np.concatenate(values) for values in zip(*fold, strict=True)] for fold in folds]
    plain, projected, propagation = zip(*combined, strict=True)
    observed = [scale(values) for values in projected]
    held = observed[1] / observed[0]
    return {
        "apertureCounts": [len(s) for s in projected],
        "plainMapRobustScales": [scale(s) for s in plain],
        "projectedMapRobustScales": observed,
        "medianProjectedOverPlainSigma": [float(np.median(s)) for s in propagation],
        "oddMapCoverageWithinOneSigma": float(np.mean(np.abs(projected[1]) <= 1)),
        "oddCalibratedCoverageWithinOneSigma": float(np.mean(np.abs(projected[1]) <= observed[0])),
        "oddCalibratedScale": held,
        "oddUncalibratedWithinTolerance": abs(observed[1] - 1) <= tolerance,
        "oddCalibratedWithinTolerance": abs(held - 1) <= tolerance,
    }


verify_projection()
cfg = json.loads(read(APERTURE / "protocollo.json", plan["apertureProtocolSha256"]))
maps = json.loads(read(WEIGHT / "acquisizione.json", plan["weightReceiptSha256"]))
align = json.loads(read(WEIGHT / "allineamento.json", plan["alignmentSha256"]))
source = json.loads(read(SCIENCE / "acquisizione.json", maps["upstreamReceiptSha256"]))
visits = set(source["visits"])
if len(visits) != 6 or visits != set(maps["visits"]) or visits != set(align["visits"]):
    raise ValueError("Visit inventory differs")
if align["acquisitionSha256"] != plan["weightReceiptSha256"]:
    raise ValueError("Alignment and weight receipts differ")
size = cfg["tileSide"]
(y0, y1), (x0, x1) = cfg["regionYX"]
cut = (slice(y0, y1), slice(x0, x1))
yy, xx = np.indices((size, size), dtype=np.float64)
design = np.stack((np.ones_like(xx), (xx - xx.mean()) / size, (yy - yy.mean()) / size), axis=-1)
results = {}
for visit in sorted(visits):
    record = source["visits"][visit]
    weight = maps["visits"][visit]
    match = align["visits"][visit]
    if (match["bestShift"]["shiftYX"] != [0, 0]
            or record["sci"]["identity"] != record["dq"]["identity"]
            or weight["identity"] != record["sci"]["identity"]):
        raise ValueError("Input alignment or exposure differs")
    science = load(SCIENCE, record["sci"], cut, cfg, "sci")
    dq = load(SCIENCE, record["dq"], cut, cfg, "dq")
    invvar = load(WEIGHT, weight, cut, cfg, "weight")
    folds = ({side: [] for side in cfg["apertureSides"]}, {side: [] for side in cfg["apertureSides"]})
    used = [0, 0]
    for i, y in enumerate(range(0, y1 - y0, size)):
        for x in range(0, x1 - x0, size):
            tile = (slice(y, y + size), slice(x, x + size))
            samples = tile_samples(science[tile], dq[tile], invvar[tile], design, cfg)
            if samples is None:
                continue
            used[i % 2] += 1
            for side, values in samples.items():
                folds[i % 2][side].append(values)
    cells = {}
    for side in cfg["apertureSides"]:
        cells[side] = describe([fold[side] for fold in folds], plan["scaleTolerance"])
        if min(cells[side]["apertureCounts"]) < cfg["minimumAperturesPerFold"]:
            raise ValueError("Insufficient independent apertures for a spatial fold")
    results[visit] = {"tileCounts": used, "apertures": cells}
selection = ROOT / "BKL046-DECam-bordi-holdout-NOIRLab-v518/selezione.json"
pairs = json.loads(read(selection, plan["selectionSha256"]))["selected"]
programs = {p[key]: p["proposal"] for p in pairs for key in ("referenceVisit", "targetVisit")}
if set(programs) != visits or len(set(programs.values())) != 3:
    raise ValueError("Frozen observing programs differ")
for visit, row in results.items():
    row["program"] = programs[visit]
    foreign = [other for other in results if programs[other] != programs[visit]]
    if len(foreign) != 4:
        raise ValueError("Unexpected observing-program grouping")
    for side, cell in row["apertures"].items():
        factor = float(np.median([results[v]["apertures"][side]["projectedMapRobustScales"][0] for v in foreign]))
        held = cell["projectedMapRobustScales"][1] / factor
        cell["oddLeaveProgramOutScale"] = held
        cell["oddLeaveProgramOutWithinTolerance"] = abs(held - 1) <= plan["scaleTolerance"]
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
                  "projectionAnalyticCheck": True, "visits": results, "nativeStarted": False,
                  "scientificClosure": False}, indent=2, sort_keys=True, allow_nan=False))
