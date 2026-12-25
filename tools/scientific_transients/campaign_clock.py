"""Audit LCO shutter cards on nominal 86400-second days. No UTC attestation."""
import datetime as dt
import re

_NS = 10**9
_DAY = 86400 * _NS
_EPOCH = dt.date(1858, 11, 17)
_FIELDS = {"DATE-OBS", "MJD-OBS", "UTSTART", "UTSTOP", "EXPTIME", "TIMESYS"}


def _fixed(value):
    if not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,9})?", value):
        raise ValueError("CLOCK_DECIMAL")
    whole, _, fraction = value.partition(".")
    return int(whole) * _NS + int(fraction.ljust(9, "0"))


def _time(value):
    if not re.fullmatch(r"[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,9})?", value):
        raise ValueError("CLOCK_FORMAT")
    h, m, s = value.split(":")
    if int(h) >= 24 or int(m) >= 60 or _fixed(s) >= 60 * _NS:
        raise ValueError("CLOCK_RANGE")
    return (int(h) * 3600 + int(m) * 60) * _NS + _fixed(s)


def _read(cards):
    if (type(cards) is not dict or set(cards) != _FIELDS
            or any(type(v) is not str or len(v) > 32 for v in cards.values())
            or cards["TIMESYS"] != "UTC"):
        raise ValueError("CLOCK_FIELDS")
    date, _, time = cards["DATE-OBS"].partition("T")
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", date):
        raise ValueError("CLOCK_DATE")
    day = (dt.date.fromisoformat(date) - _EPOCH).days
    start, stop = _time(cards["UTSTART"]), _time(cards["UTSTOP"])
    exposure = _fixed(cards["EXPTIME"])
    if not 0 < exposure < _DAY or stop <= start:
        raise ValueError("CLOCK_SPAN")
    # Keep MJD and the shutter on the reported calendar date. No day wrapping.
    mjd = _fixed(cards["MJD-OBS"]) * 86400 - day * _DAY
    date_time = _time(time)
    if not 0 <= mjd < _DAY or abs(date_time - start) >= _DAY // 2:
        raise ValueError("CLOCK_DAY_AMBIGUOUS")
    return dict(day=day, start=start, stop=stop, date=date_time, mjd=mjd, exposure=exposure)


def audit_triplet(pairs):
    """Compare three (raw, reduced) card pairs in supplied order without sorting."""
    if type(pairs) is not list or len(pairs) != 3:
        raise ValueError("CLOCK_TRIPLET")
    frames, spans = [], []
    for pair in pairs:
        if type(pair) is not tuple or len(pair) != 2:
            raise ValueError("CLOCK_PAIR")
        raw, reduced = map(_read, pair)
        if raw != reduced:
            raise ValueError("CLOCK_PAIR_MISMATCH")
        start, stop, exposure = raw["start"], raw["stop"], raw["exposure"]
        if max(start, raw["date"], raw["mjd"]) + exposure >= _DAY:
            raise ValueError("CLOCK_DAY_AMBIGUOUS")
        starts = start, raw["date"], raw["mjd"]
        base = raw["day"] * _DAY
        spans.append((base + min(starts), base + max(stop, max(starts) + exposure)))
        frames.append(dict(startMinusDateNs=start - raw["date"],
                           startMinusMjdNs=start - raw["mjd"],
                           shutterMinusExposureNs=stop - start - exposure))
    gaps = [b[0] - a[1] for a, b in zip(spans, spans[1:])]
    return dict(frames=frames, gapNs=gaps, separated=all(x > 0 for x in gaps),
                timeStatus="UNKNOWN", acquiredUTC=None)
