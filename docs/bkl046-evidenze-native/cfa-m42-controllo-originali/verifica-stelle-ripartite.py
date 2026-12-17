"""Fit geometric models for M42 using disjoint spatial cells for validation."""
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
from zipfile import ZipFile

root, decoder, dependencies, scipy_path, vc = map(Path, sys.argv[1:])
manifest = (root / "acquisizione.json").read_bytes()
manifest_pin = "64a6940383b2b337ac5f21b5c67cce9f67211304f1850f4e334cd8b8a7363568"
if sha256(manifest).hexdigest() != manifest_pin:
    raise ValueError("M42 input manifest changed")
captures = json.loads(manifest)["originals"]
rows = sorted((x for x in captures if x["member"].split("/")[-2] == "lights"),
              key=lambda x: (x["originalLocalTime"], x["name"]))
if len(rows) != 16:
    raise ValueError("Expected 16 light frames")

packages = decoder / "rawpy-wheel"
wheel = decoder / "rawpy-0.25.1-cp312-cp312-win_amd64.whl"
decoder_pin = "fb91f8fb21b56037ecc3c062ce2de4d97fdc7d4ecb1d2738280461d74c593562"
if sha256(wheel.read_bytes()).hexdigest() != decoder_pin:
    raise ValueError("Decoder wheel changed")
with ZipFile(wheel) as archive:
    for name in archive.namelist():
        if name.startswith("rawpy/") and not name.endswith("/"):
            if archive.read(name) != (packages / name).read_bytes():
                raise ValueError(f"Unpinned decoder member: {name}")
handles = [os.add_dll_directory(str(d)) for d in (packages / "rawpy", vc)]
sys.path[:0] = [str(packages), str(dependencies), str(scipy_path)]
import numpy as np
import rawpy
import scipy
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.signal import correlate

radius = 10
search = 65
cells = (4, 6)
per_cell = 5
center = np.array([970., 650.])
rng = np.random.default_rng(42)


def image(row):
    path = root / row["name"]
    if sha256(path.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError(f"Original differs: {row['name']}")
    with rawpy.imread(str(path)) as raw:
        values = raw.raw_image_visible
        first = values[0::2, 1::2]
        second = values[1::2, 0::2]
        green = (first.astype(np.float32) + second) * 0.5
        full = (first >= raw.white_level - 16) | (second >= raw.white_level - 16)
    dog = gaussian_filter(green, 0.85) - gaussian_filter(green, 3.2)
    return dog, full


def find_stars(dog, saturated):
    peaks = dog == maximum_filter(dog, size=17)
    peaks &= ~maximum_filter(saturated, size=13)
    borders = [np.linspace(search+radius+2, d-search-radius-2, n+1, dtype=int)
               for d,n in zip(dog.shape, cells)]
    for iy, (y0,y1) in enumerate(zip(borders[0][:-1], borders[0][1:])):
        for ix, (x0,x1) in enumerate(zip(borders[1][:-1], borders[1][1:])):
            yy,xx = np.where(peaks[y0:y1, x0:x1])
            yy += y0
            xx += x0
            indices = np.argsort(dog[yy,xx], kind="stable")[-per_cell:][::-1]
            for i in indices:
                y,x = int(yy[i]), int(xx[i])
                yield y,x,iy,ix, dog[y-radius:y+radius+1, x-radius:x+radius+1]


def sum_windows(values, side):
    integral = np.pad(values, ((1,0),(1,0))).cumsum(0).cumsum(1)
    return integral[side:,side:] - integral[:-side,side:] - integral[side:,:-side] + integral[:-side,:-side]


def match(y, x, patch, dog):
    margin = search + radius
    crop = dog[y-margin:y+margin+1, x-margin:x+margin+1].astype(float)
    ref = patch.astype(float) - float(patch.mean())
    sums = sum_windows(crop, ref.shape[0])
    ss = sum_windows(crop*crop, ref.shape[0]) - sums*sums/ref.size
    corr = correlate(crop, ref, mode="valid", method="fft")
    corr /= np.sqrt(np.maximum(ss, 1e-10) * max(np.sum(ref**2), 1e-10))
    cy,cx = np.unravel_index(np.argmax(corr), corr.shape)
    if not (0 < cy < len(corr)-1 and 0 < cx < len(corr)-1):
        return None
    peak = float(corr[cy,cx])
    mask = np.ones(corr.shape, dtype=bool)
    mask[max(0,cy-3):cy+4, max(0,cx-3):cx+4] = False
    if peak < 0.65 or peak - float(corr[mask].max()) < 0.025:
        return None

    def refine(a,b,c):
        convexity = a-2*b+c
        if convexity >= -1e-10:
            return 0.
        return float(np.clip(0.5*(a-c)/convexity, -0.5, 0.5))

    dx = cx-search + refine(corr[cy,cx-1],peak,corr[cy,cx+1])
    dy = cy-search + refine(corr[cy-1,cx],peak,corr[cy+1,cx])
    return x+dx,y+dy,peak


def design(kind, xy):
    x,y = (xy-center).T
    zeros = np.zeros(len(x))
    ones = np.ones(len(x))
    if kind == "translation":
        return np.stack((ones, zeros, zeros, ones), axis=-1).reshape(-1,2)
    if kind == "similarity":
        return np.stack((ones, zeros, x, -y, zeros, ones, y, x), axis=-1).reshape(-1,4)
    return np.stack((ones, zeros, x, y, zeros, zeros, zeros, ones, zeros, zeros, x, y),
                    axis=-1).reshape(-1,6)


def evaluate(kind, points, targets, training, holdout):
    grid = design(kind, points).reshape(len(points),2,-1)
    delta = targets-points
    fit_grid = grid[training]
    fit_delta = delta[training]
    if len(fit_grid) < 12 or len(grid[holdout]) < 12:
        return None
    trial_size = 3 if kind == "affine" else 2
    best = None
    for _ in range(160):
        sample = rng.choice(len(fit_grid), size=trial_size, replace=False)
        trial = fit_grid[sample].reshape(2*trial_size,-1)
        coeff, _, rank, _ = np.linalg.lstsq(trial, fit_delta[sample].ravel(), rcond=None)
        if rank != trial.shape[1]:
            continue
        error = np.linalg.norm(fit_grid @ coeff - fit_delta, axis=1)
        inliers = error <= 1.0
        score = (int(inliers.sum()), -np.minimum(error, 1.).sum())
        if best is None or score > best[0]:
            best = (score, inliers)
    if best is None or best[0][0] < 8:
        return None
    fit = fit_grid[best[1]].reshape(2*best[0][0],-1)
    coeff = np.linalg.lstsq(fit, fit_delta[best[1]].ravel(), rcond=None)[0]
    residual = np.linalg.norm(grid @ coeff-delta, axis=1)*2
    test = residual[holdout]
    return {
        "trainInliers": best[0][0], "holdoutCount": len(test),
        "holdoutMedianSensorPx": float(np.median(test)),
        "holdoutP90SensorPx": float(np.percentile(test,90)),
        "holdoutWithinTwoSensorPx": int((test <= 2).sum()),
        "coefficientsGreen": coeff.tolist(),
    }


ref_dog, ref_sat = image(rows[0])
references = list(find_stars(ref_dog, ref_sat))
def verify_controls(dog, refs):
    zero = [(x,y,match(y,x,patch,dog)) for y,x,_,_,patch in refs]
    zero = [(x,y,result) for x,y,result in zero if result is not None]
    control = np.roll(dog, (7, -13), axis=(0, 1))
    translated = [(x,y,match(y,x,patch,control)) for y,x,_,_,patch in refs]
    translated = [(x,y,result) for x,y,result in translated if result is not None]
    for label, measured, dx, dy in (("identity",zero,0,0), ("translated",translated,-13,7)):
        exact = all(round(tx-x) == dx and round(ty-y) == dy for x,y,(tx,ty,_) in measured)
        if len(measured) < 48 or not exact:
            raise ValueError(f"{label} match control failed: {len(measured)}, {exact}")
    return len(zero), len(translated)


zero_count, translated_count = verify_controls(ref_dog, references)
results = []
for row in rows:
    dog, _ = image(row)
    matched = []
    for y,x,iy,ix,patch in references:
        result = match(y,x,patch,dog)
        if result is not None:
            matched.append([x,y,*result,iy,ix])
    arr = np.asarray(matched).reshape(-1,7)
    training = (arr[:,5] + arr[:,6]) % 2 == 0
    holdout = ~training
    models = {kind: evaluate(kind, arr[:,:2], arr[:,2:4], training, holdout)
              for kind in ("translation","similarity","affine")}
    results.append({
        "name": row["name"], "matches": len(matched), "holdoutMatches": int(holdout.sum()),
        "trainCells": len({tuple(pair) for pair in arr[training,5:7]}),
        "holdoutCells": len({tuple(pair) for pair in arr[holdout,5:7]}),
        "models": models, "matchedCoordinatesGreenXY": matched,
    })

report = {
    "schema": "BKL046_M42_SPATIAL_HOLDOUT_REGISTRATION_V1",
    "manifestSha256": manifest_pin, "decoderWheelSha256": decoder_pin,
    "runtime": {"numpy": np.__version__, "scipy": scipy.__version__, "libraw": rawpy.libraw_version},
    "reference": rows[0]["name"], "referenceCount": len(references), "grid": cells,
    "placedShiftControl": {"sensorXY": [-26,14], "acceptedCount": translated_count, "identityAcceptedCount": zero_count},
    "holdoutRule": "odd cell row plus column; no match in these cells entered the fitting loop",
    "trainRansacToleranceSensorPx": 2, "searchRadiusSensorPx": search*2, "results": results,
}
path = root / "riscontro-stelle-ripartite.json"
with path.open("x", encoding="utf-8", newline="\n") as out:
    print(json.dumps(report, indent=2, sort_keys=True), file=out)
summary = [[r["name"],r["matches"],r["holdoutMatches"],
            {k: round(v["holdoutP90SensorPx"],2) if v else None for k,v in r["models"].items()}]
           for r in results]
print(json.dumps(summary))