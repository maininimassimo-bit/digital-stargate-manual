import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits

here = Path(__file__).parent
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)
source = here.parent / "BKL046-DECam-bordi-holdout-FITS-v519"
scale_factor = 1.482602218505602


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path, pin, size=None):
    raw = path.read_bytes()
    if digest(raw) != pin or (size is not None and len(raw) != size):
        raise ValueError(f"Input mismatch: {path.name}")
    return raw


def scale(values):
    return float(scale_factor * np.median(np.abs(values - np.median(values))))


def tile_samples(image, good, size):
    y, x = np.indices(image.shape, dtype=np.float64)
    design = np.stack((np.ones_like(x), x - x.mean(), y - y.mean()), axis=-1)
    if good.mean() < plan["minimumKeptFraction"]:
        return None
    keep = good.copy()
    for _ in range(2):
        beta = np.linalg.lstsq(design[keep], image[keep], rcond=None)[0]
        resid = image - design @ beta
        valid = resid[keep]
        spread = scale(valid)
        if spread <= 0 or not np.isfinite(spread):
            return None
        keep &= np.abs(resid - np.median(valid)) <= plan["pixelClipMad"] * spread
        if keep.mean() < plan["minimumKeptFraction"]:
            return None
    result = {}
    for side in plan["apertureSides"]:
        layout = (size // side, side, size // side, side)
        valid_apertures = keep.reshape(layout).all(axis=(1, 3))
        sums = resid.reshape(layout).sum(axis=(1, 3))
        result[side] = sums[valid_apertures] / (side * spread)
    return result


receipt = json.loads(read(source / "acquisizione.json", plan["acquisitionSha256"]))
if len(receipt["visits"]) != 6:
    raise ValueError("Unexpected visit count")
size = plan["tileSide"]
(y0, y1), (x0, x1) = plan["regionYX"]
coverage = {}
for visit, products in sorted(receipt["visits"].items()):
    loaded = {}
    for role in ("sci", "dq"):
        meta = products[role]
        path = source / f"{visit}-{role}.fits"
        if path.name != meta["file"] or products["sci"]["identity"] != products["dq"]["identity"]:
            raise ValueError("Wrong science/mask pairing")
        read(path, meta["sha256"], meta["bytes"])
        with fits.open(path, memmap=False) as image:
            chip = image["S12"]
            if chip.data.shape != tuple(plan["scienceShapeYX"]):
                raise ValueError(f"Unexpected detector shape {chip.data.shape}")
            if role == "sci" and chip.header["DETSEC"] != plan["scienceDetsec"]:
                raise ValueError("Unexpected science DETSEC")
            loaded[role] = chip.data[y0:y1, x0:x1].astype(np.float64)
    img, dq = loaded["sci"], loaded["dq"]
    good = np.isfinite(img) & (dq == 0)
    folds = ({side: [] for side in plan["apertureSides"]}, {side: [] for side in plan["apertureSides"]})
    used = [0, 0]
    for i, y in enumerate(range(0, y1 - y0, size)):
        for x in range(0, x1 - x0, size):
            cut = (slice(y, y + size), slice(x, x + size))
            samples = tile_samples(img[cut], good[cut], size)
            if samples is None:
                continue
            used[i % 2] += 1
            for side, values in samples.items():
                folds[i % 2][side].append(values)
    cells = {}
    for side in plan["apertureSides"]:
        normalized = [np.concatenate(fold[side]) for fold in folds]
        counts = [len(fold) for fold in normalized]
        if min(counts) < plan["minimumAperturesPerFold"]:
            raise ValueError(f"Insufficient apertures for {visit} at side {side}: {counts}")
        observed = [scale(fold) for fold in normalized]
        held = observed[1] / observed[0]
        cells[side] = {"apertureCounts": counts, "scaleRelativeToIndependentPixels": observed,
                       "oddHeldOutScaleOverEven": held,
                       "withinTolerance": abs(held - 1) <= plan["heldOutScaleTolerance"]}
    coverage[visit] = {"tileCounts": used, "apertures": cells}
print(json.dumps({"schema": plan["schema"], "protocolSha256": digest(plan_bytes),
                  "visits": coverage, "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True, allow_nan=False))
