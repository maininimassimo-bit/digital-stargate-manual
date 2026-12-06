"""Measure masked cross-dispersion profiles with and without local continuum subtraction."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np

CONTINUUM = ((6530, 6540), (6600, 6610))
WINDOWS = ((6556, 6575), (6557, 6572), (6555, 6577))


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: fingerprint differs")
    return data


def distance(first, second):
    return abs((first - second + 180) % 360 - 180)


def direct_center(directory, report, helper):
    direct, = [item for item in report["hst"] if item["opticalElement"] == "MIRVIS"]
    if not (direct["pointing"]["apertureWithin5Arcsec"] and direct["pointing"]["insideImageWithMargin"]):
        raise ValueError("Direct frame fails actual pointing criteria")
    helper["read"](directory / direct["file"], direct["sha256"], direct["bytes"])
    with fits.open(directory / direct["file"], memmap=False) as stack:
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=FITSFixedWarning, message=".*datfix.*")
            wcs = WCS(stack["SCI"].header, fobj=stack).celestial
        pos = SkyCoord(*report["hstTargetJ2000"], unit=("hourangle", "deg"))
        x, y = map(float, wcs.world_to_pixel(pos))
        origin, raised = wcs.pixel_to_world(x, y), wcs.pixel_to_world(x, y + 1)
        return round(y), float(origin.position_angle(raised).deg)


def masks(frame):
    return (frame["dq"] == 0) & np.isfinite(frame["rate"]) & np.isfinite(frame["err"]) & (frame["err"] > 0)


def background_corrected(frame, rows, outer, columns, mask, own):
    side = []
    for col in columns:
        sample = frame["rate"][outer, col][own[outer, col]]
        if len(sample) < 20:
            raise ValueError("Less than 20 clean pixels for a spatial background")
        side.append(np.median(sample))
    rate = frame["rate"][np.ix_(rows, columns)] - np.asarray(side)[None, :]
    valid = mask[np.ix_(rows, columns)]
    support = valid.sum(axis=1)
    if np.min(support) < .7 * len(columns):
        raise ValueError("Less than 70 percent DQ-clean spectral support")
    return np.where(valid, rate, 0).sum(axis=1) / support, int(support.min())


def measure(frame, other_mask, position, helper):
    rows = position + np.arange(-32, 33)
    outer = position + np.r_[-66:-41, 42:67]
    own = masks(frame)
    common = own if other_mask is None else own & other_mask
    if outer.min() < 0 or outer.max() >= common.shape[0]:
        raise ValueError("Background outside detector")
    wavelength = frame["wave"]
    side_band = np.logical_or.reduce([(wavelength >= a) & (wavelength <= b) for a, b in CONTINUUM])
    cols = np.flatnonzero(side_band)
    density, side_support = background_corrected(frame, rows, outer, cols, common, own)
    trial_rows = []
    for start, end in WINDOWS:
        try:
            cols = np.flatnonzero((wavelength >= start) & (wavelength <= end))
            mean, support = background_corrected(frame, rows, outer, cols, common, own)
            profile = mean * len(cols)
            continuum_removed = (mean - density) * len(cols)
            widths = []
            for item in (profile, continuum_removed):
                if not np.all(np.isfinite(item)):
                    raise ValueError("Profile contains invalid points")
                if np.max(item) <= 0:
                    raise ValueError("No positive profile")
                shape = helper["widths"](rows, item, position)
                widths.append(float(np.diff(shape["crossingsDetectorRows"])[0] * frame["arcsecPerRow"]))
            trial_rows.append({"windowAngstrom": [start, end], "validColumns": support,
                               "fwhmWithContinuumArcsec": widths[0], "fwhmAfterContinuumArcsec": widths[1],
                               "spatialOffsetsArcsec": ((rows - position) * frame["arcsecPerRow"]).tolist(),
                               "continuumRemovedProfile": continuum_removed.tolist()})
        except (ValueError, AssertionError) as exc:
            trial_rows.append({"windowAngstrom": [start, end], "failure": str(exc) or "No stable half-maximum crossing"})
    return {"file": frame["file"], "seconds": frame["exposure"], "minContinuumColumns": side_support,
            "sharedDqCoverage": other_mask is not None, "windows": trial_rows}


def evaluate(root, report, helper):
    folder = root / "fits" / report["target"]
    attempts, frames = [], []
    try:
        position, angle = direct_center(folder, report, helper)
    except (ValueError, OSError, KeyError, AssertionError) as exc:
        return {"target": report["target"], "directFailure": str(exc) or "Direct centre could not be verified",
                "profiles": [], "failures": report["sourceFailures"]}
    for item in (record for record in report["hst"] if record["opticalElement"] == "G750M"):
        try:
            if not item["pointing"]["apertureWithin5Arcsec"]:
                raise ValueError("Spectrograph aperture exceeds 5 arcsec from catalogue")
            frame = helper["spectrogram"](folder / item["file"], item)
            if distance(frame["angle"], angle) >= .15 or distance(frame["apertureAngle"], angle) >= .15:
                raise ValueError("Direct and spectral profile axes differ by at least 0.15 degree")
            frames.append(frame)
        except (ValueError, KeyError, OSError, AssertionError) as exc:
            attempts.append({"file": item["file"], "failure": str(exc) or "FITS wavelength, aperture or shape differs"})
    shared_ok = len(frames) == 2 and np.array_equal(frames[0]["wave"], frames[1]["wave"])
    shared_ok = shared_ok and frames[0]["arcsecPerRow"] == frames[1]["arcsecPerRow"]
    profiles = []
    for i, frame in enumerate(frames):
        try:
            profiles.append(measure(frame, masks(frames[1-i]) if shared_ok else None, position, helper))
        except (ValueError, AssertionError) as exc:
            attempts.append({"file": frame["file"], "failure": str(exc) or "Profile controls failed"})
    return {"target": report["target"], "directCentreRow": position, "directAxisAngle": angle,
            "sameWavelengthSpatialScaleForPair": shared_ok, "profiles": profiles,
            "failures": report["sourceFailures"] + attempts}


def main(directory, acquisition, acquisition_digest, helper_path, helper_digest, output):
    pinned(helper_path, helper_digest)
    helper = runpy.run_path(str(helper_path))
    report = json.loads(pinned(acquisition, acquisition_digest))
    controls = [evaluate(directory, row, helper) for row in report["report"]]
    result = {
        "schema": "BKL046_DEMCELS_STIS_EIGHT_SPATIAL_CONTROLS_V1",
        "acquisitionSha256": acquisition_digest, "profileHelperSha256": helper_digest,
        "continuumWindowsNominalAngstrom": CONTINUUM, "targets": len(controls),
        "targetsWithUsableProfile": sum(any(any("fwhmAfterContinuumArcsec" in w for w in profile["windows"])
                                            for profile in item["profiles"]) for item in controls),
        "fullTwoDimensionalResponse": False, "absolutePsfQualified": False, "scientificClosure": False,
        "controls": controls,
    }
    with output.open("x", encoding="utf-8", newline="\n") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    root, acquisition, digest, helper, helper_digest, output = sys.argv[1:]
    main(Path(root), Path(acquisition), digest, Path(helper), helper_digest, Path(output))

