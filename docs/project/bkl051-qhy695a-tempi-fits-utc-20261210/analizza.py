"""Verify and analyse proposed FITS input for the BKL-051 acquisition plan."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import stat

from astropy.io import fits

from misura import fit, level, pair


PLAN_SHA = "44a603b36406f68661aab68737109b2a62cebad40e0cf0ea3abe6a817de1a01e"


def hex_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value)


def plain_file(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise ValueError("INPUT_REQUIRES_REGULAR_FILE")
    return info


def timestamp(text):
    value = datetime.fromisoformat(text)
    if value.tzinfo is None:
        raise ValueError("TIMESTAMP_REQUIRES_TIMEZONE")
    return value


def fits_timestamp(header):
    """Use only the frame's explicit time scale or a UTC offset in its timestamp."""
    count = header.count("TIMESYS") if "TIMESYS" in header else 0
    if count > 1:
        raise ValueError("FITS_HEADER_CARD_TIMESYS")
    if count == 1 and header["TIMESYS"] != "UTC":
        raise ValueError("FITS_CAPTURE_TIMESCALE")
    raw = header["DATE-OBS"]
    if not isinstance(raw, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])?", raw):
        raise ValueError("FITS_CAPTURE_TIMESTAMP_FORMAT")
    # Negative zero explicitly means that the local offset is unknown.
    if raw.endswith("-00:00"):
        raise ValueError("FITS_CAPTURE_TIMESTAMP_FORMAT")
    try:
        value = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError("FITS_CAPTURE_TIMESTAMP_FORMAT") from exc
    if value.tzinfo is None:
        if not count:
            raise ValueError("TIMESTAMP_REQUIRES_TIMEZONE")
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def open_frame(directory, entry, kind, settings, camera_sha, session, seen):
    name = entry["file"]
    expected_hash = entry["sha256"]
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*\.fits", name, re.IGNORECASE)
            or not hex_sha(expected_hash) or expected_hash in seen):
        raise ValueError("FRAME_PATH_OR_DIGEST_REUSED")
    source = directory / name
    size = plain_file(source).st_size
    # A primary UInt16 plane plus FITS headers and block padding.
    pixels = 2 * settings["geometry"][0] * settings["geometry"][1]
    if size < pixels or size > pixels + 1024 * 1024 or size % 2880:
        raise ValueError("FITS_LENGTH")
    raw = source.read_bytes()
    if len(raw) != size or sha256(raw).hexdigest() != expected_hash:
        raise ValueError("FITS_DIGEST")
    with fits.open(BytesIO(raw), memmap=False, uint=True) as images:
        if len(images) != 1:
            raise ValueError("FITS_PRIMARY_ONLY")
        image = images[0]
        header = image.header
        image.verify("exception")
        for key in ("INSTRUME", "CAMERAID", "GAIN", "OFFSET", "READOUTM", "XBINNING", "YBINNING",
                    "NAXIS1", "NAXIS2", "BITPIX", "BZERO", "BSCALE", "CCD-TEMP", "IMAGETYP",
                    "DATE-OBS", "EXPTIME"):
            if header.count(key) != 1:
                raise ValueError(f"FITS_HEADER_CARD_{key}")
        expected = {
            "INSTRUME": "695A-M", "GAIN": settings["gainSetting"], "OFFSET": settings["offsetSetting"],
            "READOUTM": settings["readoutMode"], "XBINNING": settings["binning"][0],
            "YBINNING": settings["binning"][1], "NAXIS1": settings["geometry"][0],
            "NAXIS2": settings["geometry"][1], "BITPIX": 16, "BZERO": 32768, "BSCALE": 1,
            "IMAGETYP": kind,
        }
        if kind == "FLAT":
            if header.count("FILTER") != 1:
                raise ValueError("FITS_HEADER_CARD_FILTER")
            expected["FILTER"] = settings["filter"]
        if any(header[key] != value for key, value in expected.items()):
            raise ValueError("FITS_CAPTURE_SETTINGS")
        camera_id = header["CAMERAID"]
        if (not isinstance(camera_id, str) or not camera_id
                or sha256(camera_id.encode()).hexdigest() != camera_sha):
            raise ValueError("FITS_CAMERA_IDENTITY")
        if not abs(float(header["CCD-TEMP"])-settings["temperatureTargetCelsius"]) <= 1:
            raise ValueError("FITS_CAPTURE_TEMPERATURE")
        if not session[0] <= fits_timestamp(header) <= session[1]:
            raise ValueError("FITS_CAPTURE_SESSION")
        exposure = float(header["EXPTIME"])
        if not abs(exposure-entry["exposureSeconds"]) <= 1e-6 or not exposure > 0:
            raise ValueError("FITS_EXPOSURE")
        data = image.data
        if data.shape != tuple(reversed(settings["geometry"])) or data.dtype.kind != "u" or data.dtype.itemsize != 2:
            raise ValueError("FITS_SAMPLE_FORMAT")
    seen.add(expected_hash)
    return data


def analyse(directory, manifest_bytes, plan_bytes, camera_sha):
    if sha256(plan_bytes).hexdigest() != PLAN_SHA or not hex_sha(camera_sha):
        raise ValueError("PLAN_OR_CAMERA_PIN")
    plan = json.loads(plan_bytes)
    manifest = json.loads(manifest_bytes)
    if manifest["schema"] != "BKL051_QHY695A_FITS_ACQUISITION_V1" or manifest["planSha256"] != PLAN_SHA:
        raise ValueError("ACQUISITION_MANIFEST")
    targets = plan["targetFractionsOfMeasuredNetSaturation"]
    settings = plan["settings"]
    blocks = manifest["sessions"]
    if len(blocks) != plan["independentSessions"] or len({block["id"] for block in blocks}) != len(blocks):
        raise ValueError("SESSION_IDENTITIES")
    seen = set()
    sessions = []
    previous_end = None
    for block in blocks:
        interval = timestamp(block["startUtc"]), timestamp(block["endUtc"])
        if not interval[0] < interval[1] or (previous_end is not None and interval[0] <= previous_end):
            raise ValueError("SESSION_INTERVALS")
        previous_end = interval[1]

        def measure(entries, kind, count, duration):
            if len(entries) != count or any(row["exposureSeconds"] != duration for row in entries):
                raise ValueError("MATCHED_PAIR_ROSTER")
            measurements = []
            for index in range(0, count, 2):
                a, b = (open_frame(directory, row, kind, settings, camera_sha, interval, seen)
                        for row in entries[index:index+2])
                measurements.append(pair(a, b))
            return measurements

        identities = [row["targetFraction"] for row in block["levels"]]
        if identities != targets:
            raise ValueError("LEVEL_ROSTER")
        shortest = block["shortestExposureSeconds"]
        previous_exposure = 0
        levels = []
        for row in block["levels"]:
            duration = row["exposureSeconds"]
            if not 0 < shortest <= duration or not duration > previous_exposure:
                raise ValueError("LEVEL_EXPOSURE_ORDER")
            previous_exposure = duration
            flats = measure(row["flats"], "FLAT", plan["lightFramesPerLevel"], duration)
            darks = measure(row["darks"], "DARK", plan["matchedDarkFramesPerLevel"], duration)
            levels.append(level(flats, darks))
        minimum = measure(block["shortestDarks"], "DARK", plan["shortestDarkFramesPerSession"], shortest)
        sessions.append({"levelPairs": levels, "regions": fit(levels, minimum, targets)})
    comparison = {}
    for region in sessions[0]["regions"]:
        first, second = [session["regions"][region] for session in sessions]
        if "freeSlopeAduPerElectron" in first and "freeSlopeAduPerElectron" in second:
            a, b = first["freeSlopeAduPerElectron"], second["freeSlopeAduPerElectron"]
            comparison[region] = {"slopeRatioSecondToFirst": b/a, "slopeDifferenceAduPerElectron": b-a}
    return {"schema": "BKL051_QHY695A_PHOTON_TRANSFER_OBSERVATION_V1", "verifiedFITS": len(seen),
            "manifestSha256": sha256(manifest_bytes).hexdigest(), "planSha256": PLAN_SHA,
            "sessions": sessions, "comparison": comparison,
            "scientificClosure": False, "nativeExecutions": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "manifest", "plan", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--camera-id-sha256", required=True)
    args = parser.parse_args()
    result = analyse(args.directory, args.manifest.read_bytes(), args.plan.read_bytes(), args.camera_id_sha256)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
