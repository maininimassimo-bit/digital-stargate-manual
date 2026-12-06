"""Acquire public STIS and DeMCELS measurements for new independently selected nebulae."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings
from urllib.error import HTTPError

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS

CENSUS = "35667e77aa68fc200b9d67d7e5bf875bf70385c39f1d48d0b9a8d6bfc70a44a2"
EXCLUDED = {"LMC-SMP-18", "LMC-SMP-19", "LMC-SMP-27", "LMC-SMP-30", "LMC-SMP-79"}


def pointing(path, position, mode):
    with fits.open(path, memmap=False) as stack:
        sci = stack["SCI"].header
        aperture = SkyCoord(sci["RA_APER"], sci["DEC_APER"], unit="deg")
        gap = float(position.separation(aperture).arcsec)
        out = {"catalogueToApertureArcsec": gap, "apertureWithin5Arcsec": gap <= 5}
        if mode == "MIRVIS":
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=FITSFixedWarning, message=".*datfix.*")
                wcs = WCS(sci, fobj=stack).celestial
            x, y = map(float, wcs.world_to_pixel(position))
            out["positionXY"] = [x, y]
            out["insideImageWithMargin"] = bool(66 <= x < sci["NAXIS1"] - 66 and 66 <= y < sci["NAXIS2"] - 66)
    return out


def failure(name, exc):
    return {"file": name, "errorType": type(exc).__name__, "httpStatus": getattr(exc, "code", None),
            "detail": str(exc)[:240]}


def acquire(module, root, row):
    target = row["target"]
    target_root = root / target
    target_root.mkdir(exist_ok=True)
    red = sorted((obs for obs in row["observations"] if obs["element"] == "G750M"),
                 key=lambda obs: (-obs["seconds"], obs["id"]))
    direct = max((obs for obs in row["observations"] if obs["element"] == "MIRVIS"), key=lambda obs: obs["seconds"])
    inputs = [(direct["id"] + "_crj.fits", "MIRVIS"), (red[0]["id"] + "_crj.fits", "G750M")]
    if len(red) > 1:
        inputs.append((red[1]["id"] + "_flt.fits", "G750M"))
    pos = SkyCoord(*row["positionJ2000"], unit=("hourangle", "deg"))
    errors, references, tiles = [], [], {}
    for name, mode in inputs:
        try:
            observation = module["spectrum"](target_root, name, mode, target)
            observation["pointing"] = pointing(target_root / name, pos, mode)
            references.append(observation)
        except (OSError, KeyError, ValueError, AssertionError) as exc:
            errors.append(failure(name, exc))
    for tile, selected in sorted(row["sameTileMatchedCandidates"].items()):
        tiles[tile] = []
        for _, name in sorted(selected.items()):
            try:
                tiles[tile].append(module["demcels"](target_root, name, pos, tile))
            except (OSError, KeyError, ValueError, AssertionError) as exc:
                errors.append(failure(name, exc))
    return {
        "target": target, "hstTargetJ2000": row["positionJ2000"],
        "orderedStisInputs": [name for name, _ in inputs], "hst": references,
        "demcelsTiles": tiles, "sourceFailures": errors,
    }


def main(census, helper, helper_sha, directory, output):
    raw = census.read_bytes()
    if sha256(raw).hexdigest() != CENSUS or sha256(helper.read_bytes()).hexdigest() != helper_sha:
        raise ValueError("Changed census or acquisition helper")
    catalog = json.loads(raw)
    eligible = set(catalog["targetsWithSameTilePair"]) - EXCLUDED
    selected = [row for row in catalog["rows"] if row["target"] in eligible]
    assert len(selected) == 8
    fits_root = directory / "fits"
    fits_root.mkdir(exist_ok=True)
    module = runpy.run_path(str(helper))
    with ThreadPoolExecutor(max_workers=4) as pool:
        report = list(pool.map(lambda row: acquire(module, fits_root, row), selected))
    out = {"schema": "BKL046_DEMCELS_STIS_EIGHT_NEW_CONTROLS_V1", "censusSha256": CENSUS,
           "helperSha256": helper_sha, "selectedControlTargets": 8, "report": report}
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(out, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    census, helper, digest, directory, output = sys.argv[1:]
    main(Path(census), Path(helper), digest, Path(directory), Path(output))
