"""Exercise real FITS bytes and the complete QHY695A pilot without hardware."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from astropy.io import fits
import numpy as np

from analizza import fits_timestamp, open_frame, timestamp
from pilota import analyse, PLAN_SHA


START, END = "2026-01-02T09:00:00Z", "2026-01-02T11:00:00Z"
PLAN = Path(__file__).parent.parent / "BKL051-QHY695A-Piano-Acquisizione-Gain-20261209/piano.json"
CAMERA = "synthetic-qhy695a"
CAMERA_PIN = sha256(CAMERA.encode()).hexdigest()


def refusal(expected, call):
    try:
        call()
    except ValueError as error:
        assert str(error) == expected, str(error)
    else:
        raise AssertionError(expected)


def make_frame(directory, leaf, kind, seconds, signal, date, scale="UTC", *, duplicate=False, seq=0):
    header = fits.Header({"INSTRUME": "695A-M", "CAMERAID": CAMERA, "GAIN": 15, "OFFSET": 132,
                          "READOUTM": "Normale", "XBINNING": 1, "YBINNING": 1, "CCD-TEMP": -10.,
                          "DATE-OBS": date, "EXPTIME": seconds, "IMAGETYP": kind, "SEQUENCE": seq})
    if kind == "FLAT":
        header["FILTER"] = "L-Pro"
    if scale is not None:
        header["TIMESYS"] = scale
    if duplicate:
        header.append(("TIMESYS", "UTC"))
    file = directory / leaf
    fits.writeto(file, np.full((2160, 2752), signal, dtype=np.uint16), header)
    return {"file": leaf, "sha256": sha256(file.read_bytes()).hexdigest(), "exposureSeconds": seconds}


def main():
    plan_raw = PLAN.read_bytes()
    settings = json.loads(plan_raw)["settings"]
    date = "2026-01-02T10:00:00.123"
    expected_time = timestamp(date + "Z")
    assert fits_timestamp(fits.Header({"DATE-OBS": date, "TIMESYS": "UTC"})) == expected_time
    assert fits_timestamp(fits.Header({"DATE-OBS": "2026-01-02T11:00:00.123+01:00"})) == expected_time
    for value in (date + "-00:00", date + "+00:60", date + "0000", "2026-01-02T10:00:60Z"):
        refusal("FITS_CAPTURE_TIMESTAMP_FORMAT", lambda: fits_timestamp(fits.Header({"DATE-OBS": value})))
    interval = timestamp(START), timestamp(END)
    refusal("TIMESTAMP_REQUIRES_TIMEZONE", lambda: timestamp(date))

    with TemporaryDirectory(prefix="qhy695a-fits-utc-") as work:
        directory = Path(work)
        refusals = []
        for index, (when, scale, duplicate, reason) in enumerate((
            (date, "UTC", False, None),
            (date + "Z", None, False, None),
            ("2026-01-02T11:00:00.123+01:00", None, False, None),
            (date, None, False, "TIMESTAMP_REQUIRES_TIMEZONE"),
            (date + "Z", "TAI", False, "FITS_CAPTURE_TIMESCALE"),
            (date, "UTC", True, "FITS_HEADER_CARD_TIMESYS"),
            ("2026-01-02T11:00:00.001", "UTC", False, "FITS_CAPTURE_SESSION"),
        )):
            entry = make_frame(directory, f"frame-{index}.fits", "FLAT", 1, 8010, when, scale, duplicate=duplicate)
            def read():
                return open_frame(directory, entry, "FLAT", settings, CAMERA_PIN, interval, set())
            if reason:
                refusal(reason, read)
                refusals.append(reason)
            else:
                assert np.all(read() == 8010)
            (directory / entry["file"]).unlink()

        levels = []
        for index, seconds in enumerate((0.02, 0.15, 0.40, 0.85, 1.10, 1.30)):
            level = {"exposureSeconds": seconds}
            for kind in ("FLAT", "DARK"):
                signal = 500 + (round(min(seconds, 1.0)*60000) if kind == "FLAT" else 0)
                level[kind.lower()+"s"] = [
                    make_frame(directory, f"{kind}-{index}-{seq}.fits", kind, seconds, signal, date, seq=seq)
                    for seq in range(2)
                ]
            levels.append(level)
        manifest = {"schema": "BKL051_QHY695A_EXPOSURE_PILOT_V1", "planSha256": PLAN_SHA,
                    "startUtc": START, "endUtc": END, "exposureStepSeconds": 0.001, "levels": levels}
        result = analyse(directory, json.dumps(manifest).encode(), plan_raw, CAMERA_PIN)
    assert result["verifiedFITS"] == 24
    for proposal in result["proposals"].values():
        assert len(proposal["exposures"]) == 12 and proposal["observedPlateauAdu"] == 60000.0
    print(json.dumps({"syntheticFullSizeFITS": result["verifiedFITS"], "pilotLevels": 6,
                      "recommendedExposuresPerRegion": 12, "scopeTimeExplicit": True,
                      "legacyOffsetCompatible": True, "fitsRefusals": refusals,
                      "actualEagleFITS": False, "nativeExecutions": 0, "scientificClosure": False}, indent=2))


if __name__ == "__main__":
    main()
