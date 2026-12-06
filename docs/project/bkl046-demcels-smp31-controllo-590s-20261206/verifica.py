"""Use the 590.7 s SMP31 observation with DQ zero as measured recovery reference."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy import units as u
import numpy as np

PINS = {
    "alignment": "a1d2291f4d3842d8df9482be58537d276b05df064673e51c5de091f22f92fd0f",
    "wings": "964e7b5ef4b3d3cfdac3278ad7fbdf8fd75e61e9bf795add88677c55458d0eb5",
}
CONTROL = "c4d_190108_080340"
CALIBRATION = "training only, held-out stars reported by the calibration helper"


def load(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return raw


def widths(frame, stars, train, psf):
    image, dq, wcs, _ = frame
    clean = np.where(dq == 0, image, np.nan)
    matrices = []
    for name, pos in stars:
        if name in train:
            try:
                matrices.append(psf["width"](clean, wcs, pos, 0)["covarianceSkyArcsec2"])
            except ValueError:
                continue
    if len(matrices) < 3:
        raise ValueError("Insufficient independent PSF stars")
    cov = np.median(matrices, axis=0)
    if np.linalg.eigvalsh(cov)[0] <= 0:
        raise ValueError("Nonpositive stellar PSF covariance")
    return cov, len(matrices)


def measure(target, variants, flag):
    visible = np.isin(flag, [0, 1, 2, 5, 6, 7, 8])
    missing = (flag == 3) | (flag == 4)
    if not np.all(visible | missing | (flag == -1)):
        raise ValueError("Unexpected projected mask")
    out = []
    for radius, weights in zip((1.5, 2.5, 3.5), target["weights"], strict=True):
        ap = (weights > 0) & target["valid"]
        need = ap & missing
        pixels = ap & visible
        entry = {"radiusArcsec": radius}
        if np.any(ap & ~(visible | missing)) or weights[ap].sum() / weights.sum() < .995:
            out.append(entry | {"failure": "Control ground truth or mask does not cover the aperture"})
            continue
        truth = float(weights[ap] @ target["intensity"][ap])
        known = float(weights[pixels] @ target["intensity"][pixels])
        if truth <= 0:
            out.append(entry | {"failure": "Nonpositive measured control flux"})
            continue
        entry.update(truthPerSecond=truth, visibleFluxPerSecond=known,
                     maskedAreaFraction=float(weights[need].sum() / weights[ap].sum()),
                     visibleOnlyFractionalError=known/truth - 1, models={})
        for name, (prediction, support) in variants.items():
            if np.any(need & ~support):
                entry["models"][name] = {"failure": "Insufficient template support"}
                continue
            recovered = known + float(weights[need] @ prediction[need])
            entry["models"][name] = {"recoveredPerSecond": recovered, "fractionalError": recovered/truth - 1}
        out.append(entry)
    return out


def main(directory, gaia, photometry, psf_code, mask_code, kernel_code, cal_code,
         cal_report, wing_code, align_code, output):
    load(align_code, PINS["alignment"])
    load(wing_code, PINS["wings"])
    align, wings = (runpy.run_path(str(p)) for p in (align_code, wing_code))
    align["verify"](cal_code, "calibrationScript")
    align["verify"](psf_code, "stellarPsf")
    for p, key in [(photometry, "photometry"), (mask_code, "stamp"), (kernel_code, "kernel")]:
        wings["checked"](p, key)
    photo, psf, mask, kernel = (runpy.run_path(str(p)) for p in (photometry, psf_code, mask_code, kernel_code))
    cal = json.loads(wings["checked"](cal_report, "calibration"))
    sel = runpy.run_path(str(cal_code))["candidates"](align["verify"](gaia, "gaia"))
    train, holdout = set(cal["trainingSourceIds"]), set(cal["holdoutSourceIds"])
    assert {name for name, _ in sel} == train | holdout
    rows = json.loads(wings["checked"](directory / "riscontro.json", "detectors"))["observations"]
    targets = {row["observation"]: row for row in rows}
    refs = [row["observation"] for row in rows if row["exposureSeconds"] == 30]
    source = mask["SOURCE"]
    stamps, stars, cov = {}, {}, {}
    for name in [CONTROL, *refs]:
        frame = photo["prepare"](directory, targets[name])
        stars[name] = align["stars_measure"](frame, sel, photo, psf)
        cov[name] = widths(frame, sel, train, psf)
        stamps[name] = mask["load_short"](directory, targets[name], 1, lambda _d, _r: frame)
    variance = max(np.linalg.eigvalsh(item[0])[-1] for item in cov.values()) + .015
    common = {name: wings["broaden"](stamp, variance*np.eye(2) - cov[name][0], kernel["kernel"], source)[0]
              for name, stamp in stamps.items()}
    flags = [(row["observation"], mask["project_mask"](stamps[CONTROL]["sky"], mask["load_long_mask"](directory, row)))
             for row in rows if row["exposureSeconds"] == 800]
    cases = []
    for name in refs:
        calibration = align["estimate"](stars[name], stars[CONTROL], train, holdout)
        narrow, wide = [p["scale"] for p in calibration["photometry"]]
        east, north = calibration["shiftEastNorthArcsec"]
        shift = stamps[CONTROL]["sky"].spherical_offsets_by(-east*u.arcsec, -north*u.arcsec)
        for domain, target, reference in [("native", stamps[CONTROL], stamps[name]),
                                           ("commonPSF", common[CONTROL], common[name])]:
            raw, r_ok = mask["project_template"](target, reference)
            aligned, a_ok = mask["project_template"](target | {"sky": shift}, reference)
            choices = {"base": (narrow*raw, r_ok), "shiftedWide": (wide*aligned, a_ok)}
            for mid, flag in flags:
                cases.append({"target": CONTROL, "reference": name, "domain": domain, "projectedMask": mid,
                              "measurements": measure(target, choices, flag)})
        stamps[name]["stellarCalibration"] = calibration
    result = {
        "schema": "BKL046_SMP31_INDEPENDENT_590S_MASKED_RECOVERY_V1",
        "inputs": PINS | wings["PINS"] | align["PINS"], "targetExposureSeconds": targets[CONTROL]["exposureSeconds"],
        "stellarCalibrationScope": CALIBRATION, "sameObjectSharesMorphology": True,
        "true800SecondSaturatedFluxRecovered": False, "scientificClosure": False,
        "commonFwhmArcsec": float(np.sqrt(8*np.log(2)*variance)),
        "trainingPsfCounts": {name: n for name, (_, n) in cov.items()},
        "stellarCalibration": {name: stamps[name]["stellarCalibration"] for name in refs},
        "cases": cases,
    }
    assert len(cases) == 96
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))