"""Check the convolved PSF in actual held-out stellar stamps."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
import numpy as np
from scipy.signal import fftconvolve

PSF = "895098196b860600d22b79b508aa09890ac12489a31bbdca749633fcb2bfde3b"
KERNEL = "32c91786cfc2188b08e34a439da6e27d4d9a478eb6f705a763720ccf70136b26"
TO_FWHM = float(np.sqrt(8 * np.log(2)))


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def measurements(image, dq, wcs, source, cov, fit, kernel):
    x, y = map(float, wcs.world_to_pixel(source))
    x0, y0 = round(x)-31, round(y)-31
    x1, y1 = x0+63, y0+63
    if not (x0 >= 0 and y0 >= 0 and x1 <= image.shape[1] and y1 <= image.shape[0]):
        raise ValueError("Held-out stellar stamp outside detector")
    stamps = image[y0:y1, x0:x1]
    good = np.isfinite(stamps) & (dq[y0:y1, x0:x1] == 0)
    local_wcs = wcs[y0:y1, x0:x1]
    p = wcs.pixel_to_world(x, y)
    e = p.spherical_offsets_to(wcs.pixel_to_world(x+1, y))
    n = p.spherical_offsets_to(wcs.pixel_to_world(x, y+1))
    inverse = np.linalg.inv(np.array([[e[0].arcsec, n[0].arcsec], [e[1].arcsec, n[1].arcsec]]))
    response = kernel(inverse @ cov @ inverse.T)
    support = fftconvolve(good.astype(float), response, mode="same")
    image = fftconvolve(np.where(good, stamps, 0), response, mode="same")
    smooth = np.divide(image, support, out=np.full_like(image, np.nan), where=support >= .995)
    initial = fit(np.where(good, stamps, np.nan), local_wcs, source, 0)
    final = fit(smooth, local_wcs, source, 0)
    return {
        "rawAxesArcsec": [initial["minorArcsec"], initial["majorArcsec"]],
        "convolvedAxesArcsec": [final["minorArcsec"], final["majorArcsec"]],
    }


def main(det, gaia, psf, phot_code, stars_code, kernel_code, output):
    training = json.loads(pinned(psf, PSF))
    inputs = training["inputs"]
    values = json.loads(pinned(det / "riscontro.json", inputs["detectors"]))["observations"]
    fields = json.loads(pinned(gaia / "acquisizione-completa.json", inputs["gaiaManifest"]))["fields"]
    pinned(phot_code, inputs["prepare"])
    pinned(stars_code, inputs["stellar"])
    pinned(kernel_code, KERNEL)
    prepare = runpy.run_path(str(phot_code))["prepare"]
    m = runpy.run_path(str(stars_code))
    kernel = runpy.run_path(str(kernel_code))["kernel"]
    field, = [row for row in fields if row["target"] == "LMC-SMP-31"]
    source = SkyCoord(*field["positionDegrees"], unit="deg")
    cat = field["catalog"]
    cat_data = pinned(gaia / cat["name"], training["gaiaCatalogSha256"])
    _, sample = m["select"](cat_data, source)
    positions = {key: pos for key, _, pos in sample}
    by_obs = {row["observation"]: row for row in training["entries"]}
    results = []
    common = training["commonCircularSigmaSquaredSkyArcsec2"]
    for row in values:
        if row["exposureSeconds"] != 30:
            continue
        model = by_obs[row["observation"]]
        stars = []
        pix, dq, wcs, _ = prepare(det, row)
        add = np.eye(2) * common - np.asarray(model["medianStellarCovarianceSkyArcsec2"])
        for control in model["holdout"]:
            name = control["gaia"]
            fitted = {"gaia": name}
            try:
                fitted.update(measurements(pix, dq, wcs, positions[name], add, m["width"], kernel))
            except ValueError as exc:
                fitted["failure"] = str(exc)
            stars.append(fitted)
        results.append({"observation": row["observation"], "heldOutStarMeasurements": stars})
    data = {
        "schema": "BKL046_SMP31_COMMON_PSF_ACTUAL_HELDOUT_STARS_V1",
        "covarianceCalibrationSha256": PSF, "commonModelFwhmArcsec": TO_FWHM*np.sqrt(common),
        "reusesHeldOutPhotometryStars": True, "usesStarsForKernelFitHere": False,
        "measurements": results, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(data, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
