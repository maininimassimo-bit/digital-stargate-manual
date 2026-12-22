"""Offline, explicit UTC only. The caller must establish shutter semantics."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import re

from tools.scientific_transients.exposure_bounds import Exposure


_PATTERN = re.compile(
    r"([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})"
    r"(?:\.([0-9]{1,7}))?(Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])?"
)
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class Stamp:
    floor_utc: datetime
    remainder_100ns: int
    resolution_100ns: int

    def ticks(self):
        delta = self.floor_utc - _EPOCH
        return (delta // timedelta(microseconds=1)) * 10 + self.remainder_100ns


def parse(header):
    """Read an uncollapsed FITS header with count(key), membership and lookup."""
    for key in ("DATE-OBS", "TIMESYS"):
        if key in header and header.count(key) != 1:
            raise ValueError("DUPLICATE_" + key)
    if "TIMESYS" in header and header["TIMESYS"] != "UTC":
        raise ValueError("FITS_CAPTURE_TIMESCALE")
    raw = header.get("DATE-OBS")
    match = _PATTERN.fullmatch(raw if type(raw) is str else "")
    if not match or match[3] == "-00:00":
        raise ValueError("FITS_CAPTURE_TIMESTAMP_FORMAT")
    if not match[3] and "TIMESYS" not in header:
        raise ValueError("TIMESTAMP_REQUIRES_TIMEZONE")
    fraction = match[2] or ""
    padded = fraction.ljust(7, "0")
    try:
        zone = "+00:00" if match[3] in (None, "Z") else match[3]
        local = datetime.fromisoformat(match[1] + "." + padded[:6] + zone)
        utc = local.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError("FITS_CAPTURE_TIMESTAMP_FORMAT") from exc
    if "TIMESYS" in header and local.utcoffset() != timedelta(0):
        raise ValueError("CONFLICTING_UTC_SCALE")
    return Stamp(utc, int(padded[6]), 10 ** (7 - len(fraction)))


def from_header(header, frame_sha256, opened, closed, *, extra_stamp_error, duration_error):
    """Prepare a row for offset_ranges. All bounds and errors are in 100 ns ticks.

    Include one full printed timestamp unit in addition to the supplied error.
    EXPTIME is the decoded number of seconds. Account for decoding uncertainty
    in duration_error. Identity, row order and intervals are checked by offset_ranges.
    """
    stamp = parse(header)
    if "EXPTIME" not in header or header.count("EXPTIME") != 1:
        raise ValueError("EXPTIME_CARD")
    seconds = header["EXPTIME"]
    if type(seconds) not in (int, float) or not 0 < seconds < 2**63:
        raise ValueError("EXPTIME_VALUE")
    num, den = Decimal(str(seconds)).as_integer_ratio()
    duration, rem = divmod(num * 10_000_000, den)
    if rem or not 0 < duration < 2**63:
        raise ValueError("EXPTIME_PRECISION")
    if (type(extra_stamp_error) is not int or extra_stamp_error < 0
            or type(duration_error) is not int or not 0 <= duration_error < duration):
        raise ValueError("ERROR_BOUND")
    return Exposure(frame_sha256, stamp.ticks(), stamp.resolution_100ns + extra_stamp_error,
                    duration, duration_error, opened, closed)
