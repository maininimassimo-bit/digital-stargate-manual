"""Offline comparison of two MJD conventions for ACS. Never issues TIME_PROOF."""

import re
from fractions import Fraction

_PS = 10**12
_DAY = 86400 * _PS
# IERS Bulletins C 43, 49, 52. Limit the model to the archive search interval.
_LONG_DAYS = (56108, 57203, 57753)


def _number(text):
    if type(text) is not str or not re.fullmatch(
            r"[0-9]{1,5}(?:\.[0-9]{1,12})?(?:E\+04)?", text):
        raise ValueError("ACS_CLOCK_FORMAT")
    value = Fraction(text) * _PS
    if value.denominator != 1:
        raise ValueError("ACS_CLOCK_PRECISION")
    return int(value)


def _elapsed(text, variable):
    day, fraction = divmod(_number(text), _PS)
    if not 56000 <= day < 60000:
        raise ValueError("ACS_CLOCK_EPOCH")
    prior = sum(t < day for t in _LONG_DAYS)
    scale = 86400 + int(variable and day in _LONG_DAYS)
    return day, day * _DAY + prior * _PS + fraction * scale


def compare_exposure(*, expstart, expend, exptime, catalogue_start, catalogue_end):
    """Compare matched exposure strings. Positive offsets mean FITS is later."""
    duration = _number(exptime)
    if not 0 < duration < _DAY:
        raise ValueError("ACS_CLOCK_EXPOSURE")
    first, start = _elapsed(expstart, False)
    last, stop = _elapsed(expend, False)
    left, cat_start = _elapsed(catalogue_start, True)
    right, cat_stop = _elapsed(catalogue_end, True)
    if (first, last) != (left, right):
        raise ValueError("ACS_CLOCK_DAY_MISMATCH")
    if not (0 < stop - start < _DAY and 0 < cat_stop - cat_start < _DAY):
        raise ValueError("ACS_CLOCK_SPAN")
    return dict(
        nominalStartDeltaPs=(_number(expstart) - _number(catalogue_start)) * 86400,
        modeledStartDeltaPs=start - cat_start,
        modeledEndDeltaPs=stop - cat_stop,
        fitsSpanMinusExposurePs=stop - start - duration,
        catalogueSpanMinusExposurePs=cat_stop - cat_start - duration,
        crossesMidnight=first != last,
        crossesLeapBoundary=first != last and first in _LONG_DAYS,
        timeStatus="UNKNOWN",
        acquiredUTC=None,
    )
