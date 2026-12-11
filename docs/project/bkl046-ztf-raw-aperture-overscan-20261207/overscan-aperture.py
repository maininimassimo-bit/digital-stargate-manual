"""Quantify sensitivity of paired ZTF aperture noise to row-overscan correction."""
from hashlib import sha256
import json
from pathlib import Path
import sys

DRIVER_PIN = "fe787b49141258400d6e585f1db6607c169a44ccdbba0a30744c46852d953ef9"
REPORT_PIN = "823c4fd64e6078b84342b6bafcb6d6a13b94a4e6fbe9e99ac312a111cab71b58"

def verified(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"{path.name}: pin differs")
    return raw

base, raw_root, runtime, old, output = map(Path, sys.argv[1:])
driver = old / "covarianza-aperture.py"
script = verified(driver, DRIVER_PIN).decode("utf-8-sig")
reference = json.loads(verified(old / "riscontro.json", REPORT_PIN))
env = {}
saved = sys.argv
try:
    sys.argv = [str(driver), *map(str, (base, raw_root, runtime, output))]
    exec(compile(script[:script.index("result = {")], str(driver), "exec"), env)
finally:
    sys.argv = saved

np = env["np"]
blocks = env["blocks"]
SIZE = env["CELL"]
SHAPES = env["SHAPES"]

def variance_ratio(values):
    return float(np.var(values.sum(axis=1))/(values.shape[1]*values.var()))

def row_medians(left, right, slc):
    return np.median(left[:, slc], axis=1)-np.median(right[:, slc], axis=1)

def overscan_variance(left, right, half):
    calibration = slice(0, 15) if half == "first" else slice(15, 30)
    validation = slice(15, 30) if half == "first" else slice(0, 15)
    delta = (left-right)[:, validation]
    delta -= row_medians(left, right, calibration)[:, None]
    delta = delta[128:2944, :8]
    answer = {}
    for h, w in SHAPES:
        matrix = delta.reshape(len(delta)//h, h, 8//w, w).transpose(0, 2, 1, 3).reshape(-1, h*w)
        answer[f"{h}x{w}"] = {"varianceRatio": variance_ratio(matrix), "varianceDn2": float(np.var(matrix)),
                              "apertures": len(matrix)}
    return answer

def run(pair, earlier):
    a, b = [env["engine"]["image"](ref, env["entries"], env["loaders"], env["fits"], env["WCS"], np)
            for ref in pair["ref"]]
    if earlier["pairRefs"] != pair["ref"]:
        raise ValueError("Changed exposure roster")
    left, right = a["strip"], b["strip"]
    full = row_medians(left, right, slice(None))
    options = {"bothHalves": np.zeros_like(full), "physicalRaw": full,
               "firstHalf": full-row_medians(left, right, slice(0, 15)),
               "secondHalf": full-row_medians(left, right, slice(15, 30))}
    base_image = a["pixels"]-b["pixels"]
    support = a["good"] & b["good"]
    plane = env["plane"]
    trials = []
    for prior in earlier["trials"]:
        x, y = prior["x"], prior["y"]
        rect = np.s_[y:y+SIZE, x:x+SIZE]
        valid = support[rect]
        stable = base_image[rect]
        design = plane[valid]
        # Joint linear solve applies the same affine projection to each correction.
        all_pixels = np.stack([stable+delta[y:y+SIZE, None] for delta in options.values()], axis=-1)
        coeff = np.linalg.lstsq(design, all_pixels[valid], rcond=None)[0]
        all_images = all_pixels-plane@coeff
        outcomes = {}
        for shape in SHAPES:
            label = "x".join(map(str, shape))
            keep = blocks(valid, shape).all(axis=1)
            old_out = prior["apertures"][label]
            if keep.sum() != old_out["apertures"]:
                raise ValueError("Aperture denominator differs")
            if old_out["state"] != "MEASURED":
                outcomes[label] = {"state": old_out["state"]}
                continue
            chosen = [blocks(data, shape)[keep] for data in np.moveaxis(all_images, -1, 0)]
            ratios = {name: variance_ratio(pixels) for name, pixels in zip(options, chosen, strict=True)}
            np.testing.assert_allclose(ratios["bothHalves"], old_out["varianceRatio"], rtol=0, atol=1e-12)
            base_rows = chosen[0].sum(axis=1)
            budgets = {}
            for name, pixels in zip(options, chosen, strict=True):
                sums = pixels.sum(axis=1)
                correction = sums-base_rows
                cross = 2*np.mean((base_rows-base_rows.mean())*(correction-correction.mean()))
                change = float(np.var(sums)-np.var(base_rows))
                np.testing.assert_allclose(change, np.var(correction)+cross, rtol=1e-10, atol=1e-8)
                budgets[name] = {"apertureVarianceChangeDn2": change,
                                 "correctionVarianceDn2": float(np.var(correction)),
                                 "twiceCrossCovarianceDn2": float(cross)}
            outcomes[label] = {"state": "MEASURED", "ratioByCorrection": ratios,
                               "varianceBudgetByCorrection": budgets}
        trials.append({"x": x, "y": y, "apertures": outcomes})
    summary = {}
    for shape in SHAPES:
        label = "x".join(map(str, shape))
        rows = [r["apertures"][label]["ratioByCorrection"] for r in trials
                if r["apertures"][label]["state"] == "MEASURED"]
        summary[label] = {"cells": len(rows), "medianByCorrection": {
            name: float(np.median([r[name] for r in rows])) for name in options}}
    return {"pairRefs": pair["ref"], "trials": trials, "summary": summary,
            "heldOutOverscan": {half: overscan_variance(left, right, half) for half in ("first", "second")}}

report = {"schema": "BKL046_ZTF_PAIRED_APERTURE_OVERSCAN_SENSITIVITY_V1",
          "pins": {"apertureReport": REPORT_PIN, "apertureDriver": DRIVER_PIN},
          "sameActiveAreaPixelsForAllCorrections": True, "overscanCalibrationAndMeasurementDisjoint": True,
          "pairs": [run(p, r) for p, r in zip(env["plan"]["pairs"], reference["pairs"], strict=True)],
          "nativeExecutions": 0, "scientificClosures": 0}
with output.open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n")
