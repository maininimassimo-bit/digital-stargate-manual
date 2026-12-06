"""Repeat the artificial-mask recovery after stellar calibration of a common PSF."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

import numpy as np
from scipy.signal import fftconvolve

PSF = "895098196b860600d22b79b508aa09890ac12489a31bbdca749633fcb2bfde3b"
RECOVERY = "a4e877c8ba7cee9e41cc4821007fa85b3c0e5787ac5ea809a390c897045fd220"
KERNEL = "32c91786cfc2188b08e34a439da6e27d4d9a478eb6f705a763720ccf70136b26"
REFERENCE = "3095bb7d076d78d01091605451b75113a9b4597a394112fd685df191c6ac2d07"


def load(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def smear(short, cov_sky, variance, helper, kernel):
    source = helper["SOURCE"]
    wcs = short["wcs"]
    x, y = map(float, wcs.world_to_pixel(source))
    p = wcs.pixel_to_world(x, y)
    e = p.spherical_offsets_to(wcs.pixel_to_world(x+1, y))
    n = p.spherical_offsets_to(wcs.pixel_to_world(x, y+1))
    jac = np.array([[e[0].arcsec, n[0].arcsec], [e[1].arcsec, n[1].arcsec]])
    inv = np.linalg.inv(jac)
    add = np.eye(2) * variance - cov_sky
    response = kernel(inv @ add @ inv.T)
    if max(response.shape) > 31:
        raise ValueError("Added kernel exceeds the prepared source margin")
    support = fftconvolve(short["valid"].astype(float), response, mode="same")
    values = fftconvolve(np.where(short["valid"], short["intensity"], 0), response, mode="same")
    fully = support >= .995
    blurred = np.divide(values, support, out=np.zeros_like(values), where=fully)
    return short | {"intensity": blurred, "valid": fully}, {
        "observation": short["obs"], "extraCovarianceSkyArcsec2": add.tolist(),
        "kernelShape": list(response.shape),
        "minInputSupportWithin3p5arcsec": float(np.min(support[short["r"] <= 3.5])),
        "originalAndSmoothedFluxByAperture": [
            {
                "original": float(np.sum(np.where(short["valid"], short["intensity"], 0) * weights)),
                "smoothed": float(np.sum(np.where(fully, blurred, 0) * weights)),
            }
            for weights in short["weights"]
        ],
    }


def main(det, phot, stellar, old, recover_code, kernel_code, phot_code, output):
    psf = json.loads(load(stellar, PSF))
    baseline = json.loads(load(old, REFERENCE))
    load(recover_code, RECOVERY)
    load(kernel_code, KERNEL)
    load(phot_code, psf["inputs"]["prepare"])
    helper = runpy.run_path(str(recover_code))
    kernel = runpy.run_path(str(kernel_code))["kernel"]
    prepare = runpy.run_path(str(phot_code))["prepare"]
    values = json.loads(load(det / "riscontro.json", psf["inputs"]["detectors"]))["observations"]
    photometry = json.loads(load(phot / "riscontro.json", psf["inputs"]["photometry"]))
    scale = {row["observation"]: row["relativeScaleFromTrainingStars"] for row in photometry["shortFrames"]}
    by_obs = {row["observation"]: row for row in psf["entries"]}
    variance = psf["commonCircularSigmaSquaredSkyArcsec2"]
    if variance is None:
        raise ValueError("No common stellar covariance from the training stars")
    short, audit = [], []
    for row in values:
        if row["exposureSeconds"] != 30:
            continue
        model = by_obs[row["observation"]]
        if "medianStellarCovarianceSkyArcsec2" not in model:
            audit.append({"observation": row["observation"], "failure": model["failure"]})
            continue
        native = helper["load_short"](det, row, scale[row["observation"]], prepare)
        blurred, record = smear(native, np.asarray(model["medianStellarCovarianceSkyArcsec2"]),
                                variance, helper, kernel)
        short.append(blurred)
        audit.append(record)
    long = [(row["observation"], helper["load_long_mask"](det, row))
            for row in values if row["exposureSeconds"] == 800]
    original = {(case["observedShort"], case["independentShortTemplate"], case["appliedLongQualityMask"]): case
                for case in baseline["results"]}

    results = []
    for target in short:
        for reference in (record for record in short if record["obs"] != target["obs"]):
            projected, support = helper["project_template"](target, reference)
            for exp, pack in long:
                key = target["obs"], reference["obs"], exp
                flag = helper["project_mask"](target["sky"], pack)
                entry = {"shot": key[0], "independentTemplate": key[1], "projectedRealLongMask": key[2]}
                try:
                    entry.update(helper["assess"](target, projected, support, flag))
                    matched = {v["radiusArcsec"]: v for v in original[key]["apertures"]}
                    for new in entry["apertures"]:
                        past = matched[new["radiusArcsec"]]
                        if "fixedStellarScaleFractionalError" in past:
                            new["beforeMatchingFixedStellarError"] = past["fixedStellarScaleFractionalError"]
                except ValueError as exc:
                    entry["failure"] = str(exc)
                results.append(entry)
    result = {
        "schema": "BKL046_SMP31_COMMON_STELLAR_PSF_SHORT_MASK_RECOVERY_V1",
        "covarianceCalibrationSha256": PSF, "baselineShortRecoverySha256": REFERENCE,
        "commonModelFwhmArcsec": float(np.sqrt(8 * np.log(2) * variance)),
        "shortAudit": audit, "validShortPoses": len(short), "actualLongMasks": len(long),
        "syntheticMaskAppliedAfterBroadening": True, "nativeLongRecovered": False,
        "scientificClosure": False, "cases": results,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
