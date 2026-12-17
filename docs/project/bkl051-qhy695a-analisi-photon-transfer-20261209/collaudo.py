"""Verify pair arithmetic, known simulated slopes and strict FITS ingestion."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from astropy.io import fits
import numpy as np

from analizza import open_frame, timestamp
from misura import fit, level, pair


TARGETS = [.03, .05, .08, .12, .18, .24, .32, .40, .50, .60, .70, .80]


def simulated(slope):
    rng = np.random.default_rng(31221)
    dark_level, dark_rms = 1080, 12

    def frame(mean, variance):
        return np.rint(mean + rng.normal(0, np.sqrt(variance), (256, 256))).astype(np.uint16)

    def sample(mean, variance):
        return pair(frame(mean, variance), frame(mean, variance))

    observations = []
    for fraction in TARGETS:
        signal = 50000*fraction
        observations.append(level([sample(dark_level+signal, dark_rms**2+slope*signal) for _ in range(2)],
                                  [sample(dark_level, dark_rms**2) for _ in range(2)]))
    minimum = [sample(dark_level, dark_rms**2) for _ in range(4)]
    return observations, minimum


def require_rejection(expected, callback):
    try:
        callback()
    except ValueError as exc:
        if str(exc) != expected:
            raise
    else:
        raise AssertionError(f"Expected rejection: {expected}")


def fits_cases(directory):
    settings = {"gainSetting": 15, "offsetSetting": 132, "readoutMode": "Normale", "binning": [1, 1],
                "geometry": [2752, 2160], "temperatureTargetCelsius": -10, "filter": "L-Pro"}
    pixels = np.full((2160, 2752), 8010, dtype=np.uint16)
    camera = "synthetic-control"
    pin = sha256(camera.encode()).hexdigest()
    header = fits.Header({"INSTRUME": "695A-M", "CAMERAID": camera, "GAIN": 15, "OFFSET": 132,
                          "READOUTM": "Normale", "XBINNING": 1, "YBINNING": 1, "CCD-TEMP": -10.,
                          "DATE-OBS": "2026-01-02T10:00:00+00:00", "EXPTIME": 1., "FILTER": "L-Pro",
                          "IMAGETYP": "FLAT"})
    path = directory / "frame.fits"
    fits.writeto(path, pixels, header)
    entry = {"file": path.name, "sha256": sha256(path.read_bytes()).hexdigest(), "exposureSeconds": 1.}
    interval = tuple(map(timestamp, ("2026-01-02T09:00:00+00:00", "2026-01-02T11:00:00+00:00")))
    seen = set()
    decoded = open_frame(directory, entry, "FLAT", settings, pin, interval, seen)
    if not np.array_equal(decoded, pixels):
        raise AssertionError("Full raster differs")
    cases = {
        "FRAME_PATH_OR_DIGEST_REUSED": lambda: open_frame(directory, entry, "FLAT", settings, pin, interval, seen),
        "FITS_CAMERA_IDENTITY": lambda: open_frame(directory, entry, "FLAT", settings, "0"*64, interval, set()),
        "FITS_CAPTURE_SETTINGS": lambda: open_frame(directory, entry, "DARK", settings, pin, interval, set()),
        "FITS_DIGEST": lambda: open_frame(directory, dict(entry, sha256="0"*64), "FLAT", settings, pin, interval, set()),
        "FITS_EXPOSURE": lambda: open_frame(directory, dict(entry, exposureSeconds=2), "FLAT", settings, pin, interval, set()),
    }
    for reason, callback in cases.items():
        require_rejection(reason, callback)
    return {"pixelsVerified": int(pixels.size), "rejected": list(cases)}


def main(output):
    a = np.full((16, 16), 65535, dtype=np.uint16)
    b = np.ones_like(a)
    endpoint = pair(a, b)
    if endpoint["regions"]["full"]["differenceMeanAdu"] != 65534 or not endpoint["endpointSeen"]:
        raise AssertionError("Unsigned subtraction or endpoint check differs")
    recovered = {}
    for slope in (2.4, 3.6):
        levels, minimum = simulated(slope)
        regions = fit(levels, minimum, TARGETS)
        recovered[str(slope)] = {}
        for region, row in regions.items():
            measured = row["freeSlopeAduPerElectron"]
            if abs(measured/slope-1) > .03 or abs(row["shortestExposureNoiseAdu"]-12) > .22:
                raise AssertionError("Synthetic slope or shortest-exposure noise differs")
            recovered[str(slope)][region] = measured
    failed = fit(levels, minimum[:-1]+[endpoint], TARGETS)
    for row in failed.values():
        if row["fitIneligibleReasons"] != ["UINT16_ENDPOINT_PRESENT"] or "freeSlopeAduPerElectron" in row:
            raise AssertionError("Endpoint-contaminated set produced a slope")
    require_rejection("PAIR_UINT16_GEOMETRY", lambda: pair(a.astype(np.float32), b))
    with TemporaryDirectory() as work:
        ingestion = fits_cases(Path(work))
    report = {"syntheticSlopes": recovered, "fitsIngestion": ingestion, "endpointPreventsFit": True,
              "acquiredFrames": 0, "nativeExecutions": 0, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
