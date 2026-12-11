"""Produce paired dose summaries from pinned original FITS and a synchronous monitor log."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def read(root, leaf, expected):
    relative = Path(leaf)
    path = root / relative
    require(not relative.is_absolute() and ".." not in relative.parts and
            path.resolve(strict=True) == path and path.is_file(), "SOURCE_PATH")
    raw = path.read_bytes()
    require(digest(raw) == expected, "SOURCE_PIN")
    return raw


def timepoint(value, allow_naive_utc=False):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(dt.tzinfo is not None or allow_naive_utc, "TIMESTAMP_ZONE")
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def decode_frame(raw, settings, role):
    import numpy as np
    from astropy.io import fits

    with fits.open(BytesIO(raw), memmap=False, uint=True, lazy_load_hdus=False) as archive:
        archive.verify("exception")
        image, header = archive[0].data, archive[0].header
        require(image is not None and image.ndim == 2 and np.issubdtype(image.dtype, np.integer),
                "RAW_INTEGER_IMAGE")
        require(header.get("INSTRUME") == settings["instrument"] and
                header.get("IMAGETYP") in settings["imageTypes"][role], "CAMERA_OR_IMAGE_TYPE")
        for key, expected in settings["fixedHeaderValues"].items():
            require(header.get(key) == expected, "ACQUISITION_HEADER_MISMATCH")
        clock = header.get("TIMESYS", settings.get("fitsNaiveTimescale", "UNSPECIFIED"))
        require(clock == "UTC", "FITS_CLOCK_SCALE")
        stamp = timepoint(header["DATE-OBS"], allow_naive_utc=True)
        duration = header["EXPTIME"]
        temp = header["CCD-TEMP"]
        require(number(duration) and duration > 0 and number(temp) and
                abs(temp - settings["temperatureC"]) <= settings["temperatureToleranceC"], "EXPOSURE_OR_TEMPERATURE")
        x, y, width, height = settings["rectangleXYWH"]
        require(all(type(v) is int for v in (x, y, width, height)) and x >= 0 and y >= 0 and
                width > 1 and height > 1 and y + height <= image.shape[0] and x + width <= image.shape[1],
                "MEASUREMENT_RECTANGLE")
        roi = np.array(image[y:y + height, x:x + width], dtype=np.float64)
        require(np.isfinite(roi).all(), "NONFINITE_MEASUREMENT_RECTANGLE")
        return roi, stamp, duration


def match_monitor(row, stamp, exposure, tolerance):
    if row is None:
        return None
    start, stop = timepoint(row["startUtc"]), timepoint(row["endUtc"])
    require(start < stop and abs((start - stamp).total_seconds()) <= tolerance and
            abs((stop - stamp).total_seconds() - exposure) <= tolerance, "MONITOR_WINDOW_MISMATCH")
    dose = row["integratedDose"]
    require(number(dose) and dose > 0, "MONITOR_DOSE")
    return dose


def mean_pair(frames):
    import numpy as np

    first, second = frames
    diff = second - first
    return dict(meanDn=float((first.mean() + second.mean()) / 2),
                differenceMeanDn=float(diff.mean()), centeredDifferenceVarianceDn2=float(np.var(diff, ddof=0)))


def extract(root):
    root = root.resolve(strict=True)
    spec_raw = (root / "manifest.json").read_bytes()
    spec = json.loads(spec_raw.decode("utf-8-sig"))
    require(spec["schema"] == "BKL046_CAMERA_FITS_DOSE_INPUT_V1", "MANIFEST_SCHEMA")
    config_pin = spec["configuration"]["sha256"]
    settings = json.loads(read(root, spec["configuration"]["file"], config_pin).decode("utf-8-sig"))
    monitor_pin = spec["monitor"]["sha256"]
    logger = json.loads(read(root, spec["monitor"]["file"], monitor_pin).decode("utf-8-sig"))
    require(logger["schema"] == "BKL046_EXPOSURE_DOSE_LOG_V1" and logger["referenceId"] and logger["unit"],
            "MONITOR_LOG_SCHEMA")
    tol = settings["monitorWindowToleranceSeconds"]
    require(number(tol) and tol >= 0, "CLOCK_TOLERANCE")
    frames = {}
    seen = set()
    for row in logger["rows"]:
        key = row["flatSha256"]
        require(key not in frames, "DUPLICATE_MONITOR_KEY")
        frames[key] = row
    try:
        lower, upper = settings["clipBoundsDn"]
        require(number(lower) and number(upper) and lower < upper and number(settings["usableSignalSpanDn"]) and
                0 < settings["usableSignalSpanDn"] <= upper - lower, "CLIPPING_BOUNDS")
    except (ValueError, TypeError):
        raise ValueError("CLIPPING_BOUNDS") from None
    capture_intervals = []
    output = []
    used_monitor = set()
    for row in spec["pairs"]:
        group = {}
        for role in ("flat", "dark"):
            items = row[role]
            require(len(items) == 2, "FRAME_PAIR_COUNT")
            list_frames = []
            for item in items:
                pin = item["sha256"]
                require(pin not in seen, "DUPLICATE_FITS")
                seen.add(pin)
                raw = read(root, item["file"], pin)
                image, start, duration = decode_frame(raw, settings, role)
                capture_intervals.append((start, start + timedelta(seconds=duration)))
                list_frames.append((image, start, duration, pin))
            require(list_frames[0][1] + timedelta(seconds=list_frames[0][2]) <= list_frames[1][1], "PAIR_TIME_ORDER")
            group[role] = list_frames
        flat, dark = group["flat"], group["dark"]
        times = [entry[2] for entry in flat]
        require(times == [entry[2] for entry in dark], "MATCHED_DARK_DURATION")
        doses = [match_monitor(frames.get(pin), stamp, duration, tol) for _, stamp, duration, pin in flat]
        used_monitor.update(pin for _, _, _, pin in flat if pin in frames)
        synchronized = all(value is not None for value in doses)
        f, d = (mean_pair([entry[0] for entry in group[key]]) for key in ("flat", "dark"))
        fractions = [float(((entry[0] <= lower) | (entry[0] >= upper)).mean()) for entry in flat]
        output.append(dict(session=row["session"], level=row["level"], pair=row["pair"],
            configurationSha256=config_pin, flatSha256=[entry[3] for entry in flat], darkSha256=[entry[3] for entry in dark],
            pairedMonitorDose=doses if synchronized else None, monitorSynchronized=synchronized,
            flatSeconds=times, darkSeconds=times, flatMeanDn=f["meanDn"], darkMeanDn=d["meanDn"],
            flatCenteredDifferenceVarianceDn2=f["centeredDifferenceVarianceDn2"],
            darkCenteredDifferenceVarianceDn2=d["centeredDifferenceVarianceDn2"],
            flatMeanDifferenceDn=f["differenceMeanDn"], darkMeanDifferenceDn=d["differenceMeanDn"],
            clippedFraction=max(fractions), usableSignalSpanDn=settings["usableSignalSpanDn"]))
    require(bool(output), "EMPTY_PAIR_ROSTER")
    require(used_monitor == set(frames), "UNMATCHED_MONITOR_ROWS")
    capture_intervals.sort()
    require(all(end <= next_start for (_, end), (next_start, _) in
                zip(capture_intervals, capture_intervals[1:])), "CAMERA_EXPOSURE_OVERLAP")
    return dict(schema="BKL046_CAMERA_PAIRED_DOSE_SUMMARIES_V1", configurationSha256=config_pin,
                inputManifestSha256=digest(spec_raw), doseReferenceId=logger["referenceId"],
                doseReferenceUnit=logger["unit"], monitorLogSha256=monitor_pin, rows=output)


def main(runtime, root, output):
    sys.path.insert(0, str(runtime))
    report = extract(root)
    with output.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, sort_keys=True, indent=2, allow_nan=False)
        result.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))