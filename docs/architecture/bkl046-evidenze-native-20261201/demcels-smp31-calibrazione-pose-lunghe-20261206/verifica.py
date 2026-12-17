"""Audit transferable stellar flux scales and PSFs on actual saturated SMP31 exposures."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
from astropy import units as u
import numpy as np

PINS = {
    "detectors": "532194c15c22f6fb48262a9f007b8957b798ec124f6f72f791a784d4d07c6bbd",
    "gaia": "9ae4a38ecd64252a46882649bb48414bd8328c77eb3cc9d0b3615567d98c92f3",
    "photometry": "5784037834a7fc4d08176d0a069cfe2aa2fde1db09f61f43cc6b9a42ab7ecb6a",
    "psf": "bc39fce232626a7355280a559153f7f62620de3816b93e0cffa470f3fd199282",
}
TARGET = SkyCoord(77.3342916667, -67.7903333333, unit="deg")


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def candidates(raw):
    rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    sky = SkyCoord([float(row["ra"]) for row in rows], [float(row["dec"]) for row in rows], unit="deg")
    distance = sky.separation(TARGET).arcsec
    _, neighbor, _ = sky.match_to_catalog_sky(sky, nthneighbor=2)
    result = []
    for i, row in enumerate(rows):
        mag = float(row["phot_g_mean_mag"])
        if not (10 <= distance[i] <= 150 and neighbor[i].arcsec >= 5 and 15.5 <= mag <= 19.2):
            continue
        if row["duplicated_source"].strip().lower() not in ("false", "0", "f"):
            continue
        try:
            east, north, ruwe = map(float, (row["pmra"], row["pmdec"], row["ruwe"]))
        except ValueError:
            continue
        if not (ruwe <= 1.4 and np.hypot(east, north) <= 10):
            continue
        pos = sky[i].spherical_offsets_by(east * .0028 * u.arcsec, north * .0028 * u.arcsec)
        result.append((mag, row["source_id"], pos))
    return [(name, pos) for _, name, pos in sorted(result, key=lambda row: row[:2])[:30]]


def detector(folder, obs, stars, photo, psf):
    frame = photo["prepare"](folder, obs)
    image, dq, wcs, seconds = frame
    clean = np.where(dq == 0, image, np.nan)
    results = {}
    for name, pos in stars:
        entry = {}
        try:
            measured, = photo["measure"](frame, pos, (2.5,))
            entry["photometry"] = measured
        except ValueError as exc:
            entry["photometryFailure"] = str(exc)
        try:
            shape = psf["width"](clean, wcs, pos, 0)
            entry["psfSkyCovarianceArcsec2"] = shape["covarianceSkyArcsec2"]
            entry["psfAxesArcsec"] = [shape["minorArcsec"], shape["majorArcsec"]]
        except ValueError as exc:
            entry["psfFailure"] = str(exc)
        results[name] = entry
    return {"observation": obs["observation"], "exposureNumber": obs["measurement"]["exposureNumber"],
            "exposureSeconds": seconds, "stars": results}


def admissible(row, ref):
    source = row.get("photometry", {})
    target = ref.get("photometry", {})
    return source.get("eligibleForPhotometricComparison") and target.get("eligibleForPhotometricComparison")


def scales(item, baseline, training, holdout):
    ratios = {name: measurement["photometry"]["netFluxPerSecond"] /
              baseline["stars"][name]["photometry"]["netFluxPerSecond"]
              for name, measurement in item["stars"].items() if admissible(measurement, baseline["stars"][name])}
    train = sorted(training & ratios.keys())
    test = sorted(holdout & ratios.keys())
    result = {"reference": baseline["observation"], "trainingPhotometryMatches": len(train),
              "heldOutPhotometryMatches": len(test)}
    if len(train) >= 3 and len(test) >= 2:
        scale = float(np.median([ratios[name] for name in train]))
        result["relativeFluxScale"] = scale
        result["heldOutFractionalResiduals"] = {name: ratios[name]/scale - 1 for name in test}
    else:
        result["photometryFailure"] = "Fewer than three training or two reserved photometric matches"
    covariance = [name for name in train
                  if "psfSkyCovarianceArcsec2" in item["stars"][name]
                  and "psfSkyCovarianceArcsec2" in baseline["stars"][name]]
    result["trainingPsfMatches"] = len(covariance)
    if len(covariance) >= 3:
        # Computing an exposure-wise difference for the same stars avoids swapping populations.
        dif = [np.array(item["stars"][name]["psfSkyCovarianceArcsec2"]) -
               np.array(baseline["stars"][name]["psfSkyCovarianceArcsec2"]) for name in covariance]
        matrix = np.median(dif, axis=0)
        e = np.linalg.eigvalsh(matrix)
        result["differentialPsfSkyCovarianceArcsec2"] = matrix.tolist()
        result["differentialPsfEigenvaluesArcsec2"] = list(map(float, e))
        result["positiveBroadeningOnlyCompatible"] = bool(e[0] > 0)
    return result


def main(directory, gaia, photometry, stellar, output):
    values = json.loads(checked(directory / "riscontro.json", PINS["detectors"]))["observations"]
    checked(photometry, PINS["photometry"])
    checked(stellar, PINS["psf"])
    photo = runpy.run_path(str(photometry))
    psf = runpy.run_path(str(stellar))
    stars = candidates(checked(gaia, PINS["gaia"]))
    training = {row[0] for row in stars[::2]}
    holdout = {row[0] for row in stars[1::2]}
    entries = [detector(directory, row, stars, photo, psf) for row in values if row["exposureSeconds"] in (30, 800)]
    short = [row for row in entries if row["exposureSeconds"] == 30]
    long = [row for row in entries if row["exposureSeconds"] == 800]
    assert len(short) == 6 and len(long) == 8
    for target in long:
        target["shortReferences"] = [scales(target, baseline, training, holdout) for baseline in short]
    result = {
        "schema": "BKL046_SMP31_ACTUAL_LONG_STELLAR_PHOTOMETRY_AND_PSF_V1",
        "inputs": PINS, "trainingSourceIds": sorted(training), "holdoutSourceIds": sorted(holdout),
        "comparisonsDoNotUseNebularFlux": True, "shortExposures": short, "longExposures": long,
        "nativeLongRecovered": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
