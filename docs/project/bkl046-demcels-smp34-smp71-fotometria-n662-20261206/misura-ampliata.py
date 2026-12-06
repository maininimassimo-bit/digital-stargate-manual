"""Compare short and long N662 detector fluxes for two independent control sources."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from astropy.coordinates import SkyCoord
from astropy import units as u
import numpy as np

MASKS = "91ef1fd9ccb4f83b5c64d1a363eded6c3ed70d64826c164d82b2dffe5d0dd0ad"
GAIA = "b722e14806faf6282ffe1a4a6b764ac1e43f2016be0c71c193befe1436f4b0c9"
PHOTOMETRY = "5784037834a7fc4d08176d0a069cfe2aa2fde1db09f61f43cc6b9a42ab7ecb6a"
TARGETS = {"LMC-SMP-34"}
WIDE = "1c24ebf7cdd95b9e66c2260433c7ded5d3f8f70e3d8cff654543ae31d9d1f882"
RADII = (1.5, 2.5, 3.5)


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def catalog(raw, source, image, wcs):
    rows = list(csv.DictReader(raw.decode("utf-8-sig").splitlines()))
    if len(rows) < 2 or len(rows) >= 40000:
        raise ValueError("GAIA rows absent or truncated")
    sky = SkyCoord([float(row["ra"]) for row in rows], [float(row["dec"]) for row in rows], unit="deg")
    distance = sky.separation(source).arcsec
    _, neighbor, _ = sky.match_to_catalog_sky(sky, nthneighbor=2)
    x, y = wcs.world_to_pixel(sky)
    ny, nx = image.shape
    reference_support = (x > 34) & (x < nx-34) & (y > 34) & (y < ny-34)
    found = []
    for i, row in enumerate(rows):
        mag = float(row["phot_g_mean_mag"])
        if not (10 <= distance[i] <= 300 and reference_support[i] and neighbor[i].arcsec >= 5 and 13.8 <= mag <= 19.2):
            continue
        if row["duplicated_source"].strip().lower() not in ("false", "0", "f"):
            continue
        try:
            pmra, pmdec, ruwe = map(float, (row["pmra"], row["pmdec"], row["ruwe"]))
        except ValueError:
            continue
        if not (np.hypot(pmra, pmdec) <= 10 and ruwe <= 1.4):
            continue
        pos = sky[i].spherical_offsets_by(pmra * .0028 * u.arcsec, pmdec * .0028 * u.arcsec)
        found.append((mag, row["source_id"], pos))
    return [(name, star) for _, name, star in sorted(found, key=lambda row: row[:2])[:24]]


def measure_field(masks_dir, gaia_dir, catalogue, evidence, helper):
    source = SkyCoord(*evidence["positionDegrees"], unit="deg")
    first = next(row for row in evidence["detectorMeasurements"] if row["exposureSeconds"] == 30 and "failed" not in row)
    field, _, wcs, _ = helper["prepare"](masks_dir, first)
    stars = catalog(checked(gaia_dir / catalogue["name"], catalogue["sha256"]), source, field, wcs)
    del field
    training = {row[0] for row in stars[::2]}
    holdout = {row[0] for row in stars[1::2]}
    if len(training) < 3 or len(holdout) < 2:
        raise ValueError("Fewer reference candidates than needed for split")
    cases, failures = [], []
    for row in evidence["detectorMeasurements"]:
        if "failed" in row:
            failures.append({"observation": row["observation"], "reason": row["failed"]["detail"]})
            continue
        frame = helper["prepare"](masks_dir, row)
        if abs(frame[3] - row["exposureSeconds"]) > 1e-4:
            raise ValueError("Exposure duration disagreement")
        flux = helper["measure"](frame, source, RADII)
        for ap in flux:
            ceiling = 1.5 if ap["radiusArcsec"] == 1.5 else 3.5
            flags = next(val for val in row["measurement"]["maskMetrics"] if val["radiusArcsec"] == ceiling)
            saturated = flags["saturatedFlag3"] + flags["bleedFlag4"] > 0
            ap["conservativeSaturationOrBleedCheckRadiusArcsec"] = ceiling
            ap["noSaturationOrBleedInOuterCheckedRadius"] = not saturated
            ap["eligibleForPhotometricComparison"] &= not saturated
        matches = {}
        for star, pos in stars:
            try:
                matches[star], = helper["measure"](frame, pos, (2.5,))
            except ValueError as exc:
                matches[star] = {"failure": str(exc)}
        cases.append({
            "observation": row["observation"], "exposureSeconds": frame[3],
            "uniqueExposure": row["measurement"]["exposureNumber"], "object": flux, "stars": matches,
        })
    short = [row for row in cases if row["exposureSeconds"] == 30]
    long = [row for row in cases if row["exposureSeconds"] == 800]
    if not (short and long):
        raise ValueError("Both short and long frames are required")
    helper["compare"](short + long, training, holdout)
    return {
        "target": evidence["target"], "referenceShortObservation": short[0]["observation"],
        "trainingGaiaIds": sorted(training), "heldOutGaiaIds": sorted(holdout),
        "shortFrames": short, "longFrames": long, "excludedBeforePhotometry": failures,
    }


def main(detectors, gaia, photometry, output):
    reports = json.loads(checked(detectors / "riscontro.json", MASKS))["reports"]
    gaia_fields = json.loads(checked(gaia / "acquisizione-completa.json", GAIA))["fields"]
    cat_by_name = {row["target"]: row["catalog"] for row in gaia_fields}
    checked(photometry, PHOTOMETRY)
    helper = runpy.run_path(str(photometry))
    wide = json.loads(checked(output.parent / "gaia-ampliato.json", WIDE))
    assert wide["target"] == "LMC-SMP-34" and wide["coneRadiusDegrees"] == .10
    controls = [measure_field(detectors, output.parent, wide, row, helper)
                for row in reports if row["target"] in TARGETS]
    assert len(controls) == 1
    result = {
        "schema": "BKL046_N662_SMP34_SMP71_SHORT_LONG_MASKED_FLUX_V1",
        "inputs": {"masksReportSha256": MASKS, "gaiaManifestSha256": GAIA,
                   "apertureReferenceCodeSha256": PHOTOMETRY, "expandedGaiaManifestSha256": WIDE},
        "controls": controls, "absoluteFluxCalibrated": False,
        "usedInExactMosaicVerified": False, "scientificClosure": False,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

