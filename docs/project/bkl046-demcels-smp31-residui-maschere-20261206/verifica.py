"""Audit where the held-out SMP31 residual occurs in the registered N662 pair."""
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy import units as u
from astropy.wcs import FITSFixedWarning
import numpy as np
from scipy.ndimage import shift
from scipy.signal import fftconvolve

ACQUISITION = "b722e14806faf6282ffe1a4a6b764ac1e43f2016be0c71c193befe1436f4b0c9"
TRANSFER = "48caea4355f3c7e2eef694df428181241e9df55bb1eb8c65bb3eed53adb78208"
MASK_RADII = (.6, 1.0, 1.3)


def read(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def properties(folder, meta, coordinates, core, wings):
    path = folder / meta["name"]
    data = read(path, meta["sha256"])
    with fits.open(io.BytesIO(data), memmap=False) as stack:
        h = stack[0].header
        shape = stack[0].data.shape
        value = stack[0].data[coordinates]
        keys = ("EXPTIME", "GAIN", "SATURATE", "COMBINET", "PROPID", "DATE-OBS", "BUNIT", "WEIGHT")
        selected = {key: h.get(key) for key in keys}
        return {
            "file": meta["name"], "sha256": meta["sha256"], "shape": list(shape), "hduNames": [el.name for el in stack],
            "headerFields": selected,
            "coreRawMaximum": float(np.max(value[core])),
            "wingRawMaximum": float(np.max(value[wings])),
            "pixelsAboveHeaderSaturate": int(np.count_nonzero(value >= h["SATURATE"])),
            "singleExposureDataOrFlagsPresent": False,
        }


def source_offsets(folder, field, source):
    meta = field["catalog"]
    cat = list(csv.DictReader(read(folder / meta["name"], meta["sha256"]).decode("utf-8-sig").splitlines()))
    positions = SkyCoord([float(row["ra"]) for row in cat], [float(row["dec"]) for row in cat], unit="deg")
    distance = positions.separation(source).arcsec
    neighbors = []
    for row, point, radial in zip(cat, positions, distance, strict=True):
        if radial > 7:
            continue
        moved = False
        if row["pmra"] and row["pmdec"]:
            point = point.spherical_offsets_by(float(row["pmra"]) * .0028 * u.arcsec,
                                               float(row["pmdec"]) * .0028 * u.arcsec)
            moved = True
        neighbors.append((row["source_id"], point, float(point.separation(source).arcsec), moved))
    return neighbors


def remeasure(folder, field, pair, old, module):
    a = module["image"](folder, pair["images"]["short"])
    b = module["image"](folder, pair["images"]["long"])
    source = SkyCoord(*field["positionDegrees"], unit="deg")
    short, long, core, wings, jac, _ = module["pixels"](source, a, b)
    wcs = b[1]
    x, y = map(float, wcs.world_to_pixel(source))
    xx, yy = np.meshgrid(round(x) + np.arange(-35, 36), round(y) + np.arange(-35, 36))
    pixels = wcs.pixel_to_world(xx, yy)
    known = old["allStars"]
    dx, dy = known["stellarTranslationPixelsXY"]
    shifted = shift(short, (dy, dx), order=3, mode="nearest")
    inv = np.linalg.inv(jac)
    cov = inv @ np.array(known["covarianceSkyArcsec2"]) @ inv.T
    broadened = fftconvolve(shifted, module["kernel"](cov), mode="same")
    peak = float(np.max(long[core]))
    frames = ((shifted, known["alignedUnbroadened"]), (broadened, known["stellarBroadening"]))
    residuals = [long - (pars["fitScale"] * frame + pars["fitOffset"]) for frame, pars in frames]
    assert all(abs(float(np.sqrt(np.mean(err[wings]**2)) / peak) - pars["heldOutWingRmsRelativeToLongPeak"]) < 1e-12
               for err, (_, pars) in zip(residuals, frames, strict=True))

    metrics = []
    for (frame, model), residual in zip(frames, residuals, strict=True):
        cached_wing = residual[wings] / peak
        mean = float(np.mean(cached_wing))
        fixed_scale = float(np.dot(frame[core], long[core]) / np.dot(frame[core], frame[core]))
        if fixed_scale <= 0:
            raise ValueError("Nonpositive core scale with the background fixed from the outer annulus")
        fixed = (long - fixed_scale * frame) / peak
        metrics.append({
            "coreFittedBackgroundRelativeToPeak": float(model["fitOffset"] / peak),
            "freeBackground": {
                "wingSignedMeanRelativeToPeak": mean,
                "wingCentredRmsRelativeToPeak": float(np.std(cached_wing)),
                "fractionWingSquaredErrorFromMean": mean**2 / float(np.mean(cached_wing**2)),
                "coreRmsRelativeToPeak": model["coreRmsRelativeToLongPeak"],
            },
            "fixedIndependentAnnulusBackground": {
                "coreScale": fixed_scale,
                "wingRmsRelativeToPeak": float(np.sqrt(np.mean(fixed[wings]**2))),
                "wingSignedMeanRelativeToPeak": float(np.mean(fixed[wings])),
                "coreRmsRelativeToPeak": float(np.sqrt(np.mean(fixed[core]**2))),
            },
        })

    neighbors = source_offsets(folder, field, source)
    closest = np.full(long.shape, np.inf)
    for _, point, radial, _ in neighbors:
        if radial > .8:
            closest = np.minimum(closest, pixels.separation(point).arcsec)
    results = []
    for radius in MASK_RADII:
        masked = wings & (closest <= radius)
        kept = wings & ~masked
        if not np.any(kept):
            raise ValueError("Mask removes the entire held-out region")
        values = [float(np.sqrt(np.mean(err[kept]**2)) / peak) for err in residuals]
        fractions = [float(np.sum(err[masked]**2) / np.sum(err[wings]**2)) for err in residuals]
        results.append({"radiusArcsec": radius, "wingPixelsMasked": int(masked.sum()),
                        "wingPixelsRetained": int(kept.sum()), "maskedWingEnergyFraction": fractions,
                        "remainingWingRmsRelativeToPeak": values})
    position = source.spherical_offsets_to(pixels)
    quadrant = np.sign(position[0].arcsec) + 2 * np.sign(position[1].arcsec)
    squares = residuals[1]**2
    quadrants = [
        {"east": east, "north": north, "wingResidualEnergyFraction":
         float(np.sum(squares[wings & (quadrant == east + 2*north)]) / np.sum(squares[wings]))}
        for east in (-1, 1) for north in (-1, 1)
    ]
    state = {role: properties(folder, entry, (yy, xx), core, wings) for role, entry in pair["images"].items()}
    return {"target": field["target"], "tile": pair["tile"], "imageStates": state,
            "neighborsWithin7ArcsecAtCatalogueEpoch": [
                {"sourceId": name, "offsetArcsec": radial, "positionPropagatedByProperMotion": propagated}
                for name, _, radial, propagated in sorted(neighbors, key=lambda row: row[2])
            ],
            "fullWingRmsRelativeToPeak": [pars["heldOutWingRmsRelativeToLongPeak"] for _, pars in frames],
            "modelMetricOrder": ["aligned_unbroadened", "stellar_broadening"],
            "maskedWingSensitivity": results, "wingResidualBroadeningQuadrants": quadrants,
            "signedResidualAndIndependentBackground": metrics}


def main(folder, acquisition, transfer_report, helper_file, helper_digest, output):
    read(helper_file, helper_digest)
    helper = runpy.run_path(str(helper_file))
    fields = json.loads(read(acquisition, ACQUISITION))["fields"]
    states = {(row["target"], row["tile"]): row for row in json.loads(read(transfer_report, TRANSFER))["groups"]}
    rows = [remeasure(folder, field, pair, states[field["target"], pair["tile"]], helper)
            for field in fields for pair in field["pairs"]
            if field["target"] in ("LMC-SMP-31", "LMC-SMP-71")]
    result = {
        "schema": "BKL046_DEMCELS_N662_SMP31_71_HELDOUT_RESIDUAL_NEIGHBORS_V1",
        "acquisitionSha256": ACQUISITION, "pairedTransferSha256": TRANSFER, "helperSha256": helper_digest,
        "gaiaLimitMagnitude": 20.6, "astrophysicalCauseIdentified": False,
        "individualExposureSaturationVerified": False, "scientificClosure": False, "pairs": rows,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    folder, acquisition, transfer, helper, digest, output = sys.argv[1:]
    main(Path(folder), Path(acquisition), Path(transfer), Path(helper), digest, Path(output))

