"""Measure aperture-scale covariance in fixed paired raw ZTF CCD08 quadrant samples."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

PINS = {
    "gainDriver": "3a4f5be3a5be840d664cce5d4913a49a9c553ec67373da9f981825bdbecfeac4",
    "inputs": "4cbf7fee453c433d37c79acd8674e30e4fc8fbcafe8ffc1e83f23ddf626f9369",
    "gainResult": "764d3946455507e13748cea18126ff4d214be123269fa08d15b3bf47830cf5dc",
}
SHAPES = ((1, 8), (8, 1), (4, 4), (8, 8))
MIN_BLOCKS = 32
SEED = 460822

def read(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path.name}: pin differs")
    return raw

base, raw_root, runtime, output = map(Path, sys.argv[1:])
sys.path.insert(0, str(runtime))
import numpy as np
import astropy
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

if (np.__version__, astropy.__version__) != ("2.3.5", "7.2.0"):
    raise ValueError("Unexpected scientific runtime")
warnings.filterwarnings("ignore", category=FITSFixedWarning)

prior = base / "BKL046-ZTF-Guadagno-Flat-20261207"
driver = prior / "misura.py"
read(driver, PINS["gainDriver"])
engine = runpy.run_path(str(driver))
engine["image"].__globals__["DEST"] = raw_root
plan = json.loads(read(prior / "protocollo.json", engine["PLAN"]))
manifest = json.loads(read(prior / "inputs.json", PINS["inputs"]))
baseline = json.loads(read(prior / "riscontro.json", PINS["gainResult"]))
known = [(base/"BKL046-ZTF-M20-Raw-Controlli-20261207"/"misura.py", engine["RAW"]),
         (base/"BKL046-ZTF-Raw-Rumore-DQ-20261207"/"misura.py", engine["DQ"]),
         (base/"BKL046-ZTF-Raw-Rumore-Controlli-20261207"/"misura.py", engine["NOISE"])]
loaders = []
for path, pin in known:
    read(path, pin)
    loaders.append(runpy.run_path(str(path)))
entries = {(row["ref"], row["role"]): row for row in manifest["products"]}
if manifest["protocolSha256"] != engine["PLAN"] or len(entries) != 12:
    raise ValueError("Changed observation roster")
CELL = engine["CELL"]
axis = (np.arange(CELL)-.5*(CELL-1))/CELL
yy, xx = np.meshgrid(axis, axis, indexing="ij")
plane = np.stack((np.ones_like(xx), xx, yy), axis=-1)
rng = np.random.default_rng(SEED)

def blocks(grid, shape):
    h, w = shape
    return grid.reshape(CELL//h, h, CELL//w, w).transpose(0, 2, 1, 3).reshape(-1, h*w)

def summarize(matrix):
    m = matrix.shape[1]
    sigma = float(np.var(matrix))
    if sigma <= 0:
        raise ValueError("Nonpositive original sample variance")
    ratio = float(np.var(matrix.sum(axis=1))/(m*sigma))
    permuted = rng.permutation(matrix.ravel()).reshape(matrix.shape)
    shuffled = float(np.var(permuted.sum(axis=1))/(m*sigma))
    return {"pixelsPerAperture": m, "apertures": len(matrix), "varianceRatio": ratio,
            "shuffledRatio": shuffled, "shuffledExpectation": (matrix.size-m)/(matrix.size-1)}

def measure_pair(pair, previous):
    a, b = [engine["image"](ref, entries, loaders, fits, WCS, np) for ref in pair["ref"]]
    orientations = [engine["orientation"](p, np) for p in (a, b)]
    np.testing.assert_allclose(orientations, previous["sourceFlagPeakOccupancyIdentityFlipXFlipYFlipXY"], rtol=0, atol=1e-14)
    px, py = np.meshgrid(np.linspace(128, 2943, 9), np.linspace(128, 2943, 9))
    qx, qy = b["wcs"].world_to_pixel(a["wcs"].pixel_to_world(px, py))
    max_shift = float(np.max(np.hypot(qx-px, qy-py)))
    np.testing.assert_allclose(max_shift, previous["wcsMaxShiftPx"], rtol=0, atol=1e-12)
    if max_shift > plan["maximumWindowCornerMisalignmentPx"]:
        raise ValueError("Invalid WCS comparison")
    support = a["good"] & b["good"]
    difference = a["pixels"] - b["pixels"]
    trials, rejects = [], {"mask": 0, "level": 0}
    for y in range(128, 2944, CELL):
        for x in range(128, 2944, CELL):
            rect = np.s_[y:y+CELL, x:x+CELL]
            valid = support[rect]
            if valid.mean() < plan["minimumHalfMaskedSupport"]:
                rejects["mask"] += 1
                continue
            levels = np.asarray([np.median(p["pixels"][rect][valid]) for p in (a, b)])
            if min(levels) <= 0 or abs(levels[0]-levels[1])/np.mean(levels) > plan["maximumRelativeLevelChange"]:
                rejects["level"] += 1
                continue
            data = difference[rect]
            design = plane[valid]
            coeff = np.linalg.lstsq(design, data[valid], rcond=None)[0]
            detrended = data-plane@coeff
            outcomes = {}
            for shape in SHAPES:
                keep = blocks(valid, shape).all(axis=1)
                label = "x".join(map(str, shape))
                if keep.sum() < MIN_BLOCKS:
                    outcomes[label] = {"state": "COMPLETE_APERTURES_INSUFFICIENT",
                                       "apertures": int(keep.sum())}
                    continue
                chosen = blocks(detrended, shape)[keep]
                raw = blocks(data, shape)[keep]
                row = summarize(chosen)
                row["rawVarianceRatio"] = float(np.var(raw.sum(axis=1))/(raw.shape[1]*np.var(raw)))
                outcomes[label] = {"state": "MEASURED", **row}
            trials.append({"x": x, "y": y, "skyLevelDn": float(levels.mean()), "apertures": outcomes})
    if rejects != previous["rejected"]:
        raise ValueError("Changed stable-sky cell roster")
    summary = {}
    for shape in SHAPES:
        label = "x".join(map(str, shape))
        values = [r["apertures"][label] for r in trials if r["apertures"][label]["state"] == "MEASURED"]
        if not values:
            summary[label] = {"cells": 0}
            continue
        summary[label] = {"cells": len(values), **{
            metric+"P10P50P90": np.percentile([v[metric] for v in values], [10, 50, 90]).tolist()
            for metric in ("varianceRatio", "rawVarianceRatio", "shuffledRatio", "shuffledExpectation")}}
    return {"pairRefs": pair["ref"], "stableCells": len(trials), "rejected": rejects, "wcsMaxShiftPx": max_shift,
            "summary": summary, "trials": trials}

result = {"schema": "BKL046_ZTF_PAIRED_RAW_APERTURE_COVARIANCE_V1",
          "pins": {**PINS,"protocol": engine["PLAN"]}, "seed": SEED, "minimumCompleteApertures": MIN_BLOCKS,
          "shapeOrder": "rows by columns", "pairedRawSkyDifferences": True,
          "varianceDenominatorUsesExactPixelsInCompleteApertures": True,
          "readNoiseAndSkyCovarianceSeparated": False,
          "pairs": [measure_pair(pair, prior_pair) for pair, prior_pair in zip(plan["pairs"], baseline["pairs"], strict=True)],
          "nativeExecutions": 0, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n")
