from hashlib import sha256
import json
from pathlib import Path
import sys
import warnings

sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

here = Path(__file__).parent
root = here.parent
science = root / "BKL046-DECam-bordi-holdout-FITS-v519"
weight = root / "BKL046-DECam-S12-pesi-ufficiali-v554"
plan_bytes = (here / "protocollo.json").read_bytes()
plan = json.loads(plan_bytes)
mad_factor = 1.482602218505602


def read(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def scale(values):
    return float(mad_factor * np.median(np.abs(values - np.median(values))))


def load(visit, sci_meta, w_meta):
    if sci_meta["sci"]["identity"] != sci_meta["dq"]["identity"] or w_meta["identity"] != sci_meta["sci"]["identity"]:
        raise ValueError(f"Exposure identity mismatch: {visit}")
    arrays = {}
    for kind, directory, meta in (("sci", science, sci_meta["sci"]), ("dq", science, sci_meta["dq"]),
                                  ("weight", weight, w_meta)):
        path = directory / meta["file"]
        read(path, meta["sha256"])
        with fits.open(path, memmap=False) as image:
            chip = image["S12"]
            if chip.data.shape != (4094, 2046):
                raise ValueError("Detector shape differs")
            if kind == "sci":
                if chip.header["DETSEC"] != "[10245:12284,18437:22524]":
                    raise ValueError("Detector geometry differs")
                with warnings.catch_warnings():
                    warnings.filterwarnings("ignore", category=FITSFixedWarning)
                    wcs = WCS(chip.header, naxis=2)
            arrays[kind] = chip.data.astype(np.float64 if kind != "dq" else np.int16)
    return arrays, wcs


def bright_peaks(frame):
    image = frame["sci"]
    central = image[128:-128:3, 128:-128:3]
    dq = frame["dq"][128:-128:3, 128:-128:3]
    valid = central[(dq == 0) & np.isfinite(central)]
    base = float(np.median(valid))
    threshold = base + plan["peakThresholdMad"] * scale(valid)
    inner = image[1:-1, 1:-1]
    peaks = (inner > threshold) & (frame["dq"][1:-1, 1:-1] == 0)
    for y in range(3):
        for x in range(3):
            if (y, x) != (1, 1):
                peaks &= inner > image[y:y+inner.shape[0], x:x+inner.shape[1]]
    yy, xx = np.where(peaks)
    return np.column_stack((xx + 1, yy + 1)), threshold


def isolated(points, radius):
    keep = np.empty(len(points), dtype=bool)
    for lo in range(0, len(points), 128):
        p = points[lo:lo+128]
        dx = p[:, None, 0] - points[None, :, 0]
        dy = p[:, None, 1] - points[None, :, 1]
        keep[lo:lo+len(p)] = np.count_nonzero(dx**2 + dy**2 <= radius**2, axis=1) == 1
    return keep


def aperture(frame, xy):
    x, y = xy
    inner, outer = plan["annulus"]
    if not np.all(np.isfinite(xy)):
        return None
    h, w = frame["sci"].shape
    if not (plan["centralMargin"] <= x < w-plan["centralMargin"]
            and plan["centralMargin"] <= y < h-plan["centralMargin"]):
        return None
    xi, yi = int(np.floor(x)), int(np.floor(y))
    ys, xs = np.ogrid[yi-outer:yi+outer+1, xi-outer:xi+outer+1]
    cut = (slice(yi-outer, yi+outer+1), slice(xi-outer, xi+outer+1))
    d2 = (xs-x)**2 + (ys-y)**2
    img, dq, weight = (frame[k][cut] for k in ("sci", "dq", "weight"))
    valid = np.isfinite(img) & (dq == 0) & np.isfinite(weight) & (weight > 0)
    ring = (d2 >= inner**2) & (d2 <= outer**2)
    if np.count_nonzero(ring & valid) < .9 * np.count_nonzero(ring):
        return None
    sky = img[ring & valid]
    spread = scale(sky)
    if spread <= 0 or not np.isfinite(spread):
        return None
    selected = ring & valid & (np.abs(img - np.median(sky)) <= 4*spread)
    nsky = int(np.count_nonzero(selected))
    if nsky < .85*np.count_nonzero(ring):
        return None
    sky_mean = float(np.mean(img[selected]))
    sky_mean_var = float(np.sum(1/weight[selected])) / nsky**2
    cells = {}
    for r in plan["radii"]:
        mask = d2 <= r**2
        if not np.all(valid[mask]):
            return None
        n = int(np.count_nonzero(mask))
        flux = float(np.sum(img[mask]) - n*sky_mean)
        variance = float(np.sum(1/weight[mask])) + n**2*sky_mean_var
        cells[r] = (flux, variance)
    return cells


sources = json.loads(read(science / "acquisizione.json", plan["acquisitionSha256"]))["visits"]
maps = json.loads(read(weight / "acquisizione.json", plan["weightSha256"]))["visits"]
pairs_file = root / "BKL046-DECam-bordi-holdout-NOIRLab-v518/selezione.json"
pairs = json.loads(read(pairs_file, plan["selectionSha256"]))["selected"]
summary = []
for pair in pairs:
    ref, tgt = pair["referenceVisit"], pair["targetVisit"]
    a, awcs = load(ref, sources[ref], maps[ref])
    b, bwcs = load(tgt, sources[tgt], maps[tgt])
    detected, threshold = bright_peaks(a)
    points = detected[isolated(detected, plan["isolationRadius"])]
    world = awcs.all_pix2world(points.astype(np.float64), 0)
    matched = bwcs.all_world2pix(world, 0, quiet=True)
    records = {r: [[], []] for r in plan["radii"]}
    for p, q in zip(points, matched, strict=True):
        f, g = aperture(a, p), aperture(b, q)
        if f is None or g is None:
            continue
        if f[8][0] / np.sqrt(f[8][1]) < plan["minimumReferenceSignalToDiagonalNoise"]:
            continue
        fold = int(p[1] // plan["splitStripeRows"]) % 2
        for radius in plan["radii"]:
            records[radius][fold].append((f[radius][0], f[radius][1], g[radius][0], g[radius][1]))
    report = {}
    for radius, (train, test) in records.items():
        cell = {"train": len(train), "held": len(test)}
        if min(len(train), len(test)) >= plan["minimumFoldSources"]:
            train, test = np.asarray(train), np.asarray(test)
            k = float(np.median(train[:, 2] / train[:, 0]))
            if k <= 0:
                raise ValueError("Invalid training relative throughput")
            delta = test[:, 2] - k*test[:, 0]
            z = delta / np.sqrt(test[:, 3] + k*k*test[:, 1])
            s = scale(z)
            cell.update({
                "targetOverReferenceScale": k, "heldStandardizedMad": s,
                "heldStandardizedMedian": float(np.median(z)),
                "heldWithinOneSigma": float(np.mean(np.abs(z) <= 1)),
                "heldRelativeAbsoluteResidualP95": float(np.quantile(np.abs(delta / (k*test[:, 0])), .95)),
                "withinTolerance": abs(s - 1) <= plan["scaleTolerance"],
            })
        report[radius] = cell
    summary.append({"proposal": pair["proposal"], "reference": ref, "target": tgt,
                    "referencePeakThresholdAdu": threshold, "referencePeaks": len(detected),
                    "isolatedPeaks": len(points), "apertures": report})
print(json.dumps({"schema": plan["schema"], "protocolSha256": sha256(plan_bytes).hexdigest(),
                  "pairs": summary, "nativeStarted": False, "scientificClosure": False},
                 indent=2, sort_keys=True, allow_nan=False))
