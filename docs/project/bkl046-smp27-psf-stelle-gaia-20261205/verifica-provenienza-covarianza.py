"""Check exposure provenance, saturation and the stellar Gaussian transfer."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_area
import numpy as np


KEYS = ("OBJECT", "FILTER", "N_EXP", "EXPTIME", "GAIN", "SATURATE", "DATE",
        "DATE-OBS", "DTCALDAT", "PROCTYPE", "PIPELINE", "COMBINET",
        "SOFTVERS", "RESAMPT1", "RESAMPT2", "COMMIT")
REFERENCE_SHA = "21986d5b45a5851aee19bcd6c0e3a0b91f992e06bf2b053375025d6bd5bdf84f"
GAIA_SHA = "7bcebbbd2f094a35d7d0159d0204a2bcc3c1b1e9adb5fc5ecd1e872f1309738c"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_tile(path, expected):
    if digest(path) != expected:
        raise ValueError(f"{path.name}: FITS digest mismatch")
    with fits.open(path) as hdus:
        h = hdus[0].header
        values = {key: [
            {"value": card.value, "comment": card.comment}
            for card in h.cards if card.keyword == key] for key in KEYS}
        if any(not cards or len({card["value"] for card in cards}) != 1
               for cards in values.values()):
            raise ValueError(f"{path.name}: a required header is absent or ambiguous")
        return hdus[0].data.astype(float), WCS(h).celestial, values


def tangent_jacobian(wcs, x, y):
    center = wcs.pixel_to_world(x, y)

    def difference(deltax, deltay):
        left = wcs.pixel_to_world(x-deltax/2, y-deltay/2)
        right = wcs.pixel_to_world(x+deltax/2, y+deltay/2)
        west, south = center.spherical_offsets_to(left)
        east, north = center.spherical_offsets_to(right)
        return [(east-west).arcsec, (north-south).arcsec]

    return np.array([difference(1, 0), difference(0, 1)]).T


def covariance(row, jacobian, nominal_scale):
    angle = np.deg2rad(row["axisAngleImageDegrees"])
    rot = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    fwhm = np.array([row["widthMajorArcsec"], row["widthMinorArcsec"]])
    sigma = fwhm / (2 * np.sqrt(2 * np.log(2)) * nominal_scale)
    map_to_sky = jacobian @ rot
    return (map_to_sky * sigma**2) @ map_to_sky.T


def main():
    reference, catalog, images, destination = map(Path, sys.argv[1:])
    if digest(reference) != REFERENCE_SHA or digest(catalog) != GAIA_SHA:
        raise ValueError("Pinned inputs differ")
    prior = json.loads(reference.read_text())
    with catalog.open(newline="", encoding="utf-8-sig") as file:
        coordinates = {r["source_id"]: SkyCoord(float(r["ra"]), float(r["dec"]), unit="deg")
                       for r in csv.DictReader(file)}
    tiles = {key: read_tile(images / item["file"], item["sha256"])
             for key, item in prior["fits"].items()}
    paired = {r["gaiaId"] for r in prior["pairedBothWindows"]}
    results = []
    for star in prior["fitted"]:
        sid = star["gaiaId"]
        if sid not in paired:
            continue
        coord = coordinates[sid]
        measured = {}
        for tile, (data, wcs, meta) in tiles.items():
            x, y = map(float, wcs.world_to_pixel(coord))
            ix, iy = round(x), round(y)
            limit = float(meta["SATURATE"][0]["value"])
            scale = float(np.sqrt(proj_plane_pixel_area(wcs)) * 3600)
            measured[tile] = {}
            for half, row in star["fits"][tile].items():
                n = int(half)
                stamp = data[iy-n:iy+n+1, ix-n:ix+n+1]
                if stamp.shape != (2*n+1, 2*n+1) or not np.isfinite(stamp).all():
                    raise ValueError(f"{tile}: stamp no longer matches")
                centerx, centery = row["centerOffsetPixels"]
                matrix = covariance(row, tangent_jacobian(wcs, x+centerx, y+centery), scale)
                measured[tile][half] = {"covarianceArcsec2": matrix.tolist(),
                                        "stampMaxAdU": float(stamp.max()),
                                        "stampMaxOverHeaderSaturate": float(stamp.max()/limit)}
        diff = {}
        for half, row in measured["T16"].items():
            delta = np.array(row["covarianceArcsec2"]) - np.array(measured["T05"][half]["covarianceArcsec2"])
            eig = np.linalg.eigvalsh(delta)
            diff[half] = {"eigenvaluesArcsec2": eig.tolist(),
                          "gaussianSmoothingCanMatchBothAxes": bool(np.min(eig) >= -1e-10)}
        results.append({"gaiaId": sid, "measured": measured, "deltaT16MinusT05": diff})
    report = {"schema": "BKL046_SMP27_STELLAR_PSF_PROVENANCE_COVARIANCE_V1",
              "previousResultSha256": REFERENCE_SHA, "catalogSha256": GAIA_SHA,
              "tiles": {key: {"file": prior["fits"][key], "header": item[2]} for key, item in tiles.items()},
              "dateObsSameAsProductGenerationInBothTiles": all(
                  t[2]["DATE"][0]["value"] == t[2]["DATE-OBS"][0]["value"] for t in tiles.values()),
              "constituentExposureIdentitiesVerified": False, "cases": results,
              "limitations": ["Published stack metadata; underlying exposures not established.",
                              "The stack saturation level does not bound individual raw exposures.",
                              "Covariance differences apply to fitted Gaussian cores for the paired sample."],
              "scientificClosure": False}
    with destination.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
