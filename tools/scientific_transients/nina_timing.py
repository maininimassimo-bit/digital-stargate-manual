"""Offline N.I.N.A. 3.2.0.9001 QHY single-frame header diagnostics."""

from dataclasses import dataclass
from datetime import datetime
import re


@dataclass(frozen=True)
class SoftwareTiming:
    nominal: int
    twice_midpoint_residual: int
    elapsed: tuple[int, int]
    creation_lag: tuple[int, int]


def _ticks(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{7}", value):
        raise ValueError("STAMP")
    dt = datetime.fromisoformat(value[:19])
    return ((dt.toordinal() - 1) * 86400 + dt.hour * 3600 + dt.minute * 60 + dt.second) * 10**7 + int(value[-7:])


def _duration(value):
    if not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,7})?", value):
        raise ValueError("DURATION")
    whole, _, part = value.partition(".")
    return int(whole) * 10**7 + int(part.ljust(7, "0"))


def inspect_qhy(cards, properties):
    """Check unquoted (key, text) pairs from one verified XISF, retaining duplicates.

    Caller must independently establish the acquisition software and driver.
    Unsuffixed observation times follow this writer's UTC convention only.
    All units are 100 ns. Bounds include both possible integer-tick durations
    for the truncated midpoint in ImageMetaData.SetExposureTimes (2393eae581).
    Creation lag is signed. Neither clock accuracy nor shutter timing follows.
    """
    def read(items, keys):
        result = {}
        for key, value in items:
            if key in keys:
                if key in result or type(value) is not str:
                    raise ValueError("FIELD")
                result[key] = value
        if result.keys() != keys:
            raise ValueError("MISSING")
        return result

    c = read(cards, {"DATE-OBS", "DATE-AVG", "EXPOSURE", "EXPTIME"})
    p = read(properties, {"Observation:Time:Start", "Instrument:ExposureTime", "XISF:CreationTime"})
    if c["DATE-OBS"] != p["Observation:Time:Start"]:
        raise ValueError("START_CONFLICT")
    duration = _duration(c["EXPTIME"])
    if not duration or duration != _duration(c["EXPOSURE"]) or duration != _duration(p["Instrument:ExposureTime"]):
        raise ValueError("DURATION_CONFLICT")
    created = p["XISF:CreationTime"]
    if not created.endswith("Z"):
        raise ValueError("CREATION_ZONE")
    start = _ticks(c["DATE-OBS"])
    low = 2 * (_ticks(c["DATE-AVG"]) - start)
    if low < 0:
        raise ValueError("REVERSED")
    lag = _ticks(created[:-1]) - start - low
    return SoftwareTiming(duration, low - duration, (low, low + 1), (lag - 1, lag))
