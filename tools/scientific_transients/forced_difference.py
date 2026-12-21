"""Offline fixed-position measurements on registered difference images."""

import math
from statistics import median


def _finite(x):
    return type(x) in (float, int) and abs(x) <= 1e100 and math.isfinite(x)


def aperture(stamp, mask, x, y, radius, inner, outer, scale):
    """Sum a circular aperture after annular sky subtraction, using pixel centers.

    The mask is True for usable pixels. Coordinates are zero-based, relative
    to the stamp. Return None for any masked required pixel or clipped footprint.
    """
    if (not all(map(_finite, (x, y, radius, inner, outer, scale)))
            or not 1 <= radius < inner < outer <= 128 or scale < 1e-100):
        raise ValueError("GEOMETRY_OR_SCALE")
    if type(stamp) not in (tuple, list) or not 1 <= len(stamp) <= 512:
        raise ValueError("STAMP")
    if type(mask) not in (tuple, list) or len(mask) != len(stamp):
        raise ValueError("MASK")
    if type(stamp[0]) not in (tuple, list) or not 1 <= len(stamp[0]) <= 512:
        raise ValueError("WIDTH")
    width = len(stamp[0])
    if any(type(row) not in (tuple, list) or len(row) != width
           for table in (stamp, mask) for row in table):
        raise ValueError("SHAPE")
    left, right = math.ceil(x-outer), math.floor(x+outer)
    top, bottom = math.ceil(y-outer), math.floor(y+outer)
    if left < 0 or top < 0 or right >= width or bottom >= len(stamp):
        return None
    sky, core = [], []
    missing = False
    for j in range(top, bottom+1):
        for i in range(left, right+1):
            distance = math.hypot(i-x, j-y)
            if distance > outer or radius < distance < inner:
                continue
            if type(mask[j][i]) is not bool:
                raise ValueError("MASK_VALUE")
            if not mask[j][i]:
                missing = True
                continue
            value = stamp[j][i]
            if not _finite(value):
                raise ValueError("PIXEL")
            (core if distance <= radius else sky).append(value)
    if missing or not sky or not core:
        return None
    background = median(sky)
    flux = math.fsum(v-background for v in core)/scale
    if not _finite(flux):
        raise ValueError("FLUX_RANGE")
    return flux


def _stats(target, controls):
    center = median(controls)
    return dict(target=target, median=center,
                scatter=1.4826*median(abs(v-center) for v in controls),
                ge=sum(v >= target for v in controls),
                le=sum(v <= target for v in controls))


def paired_summary(times, series, target, *, minimum=30):
    """Compare one aperture across ordered epochs using common control IDs.

    Each series is an ordered list of fluxes or explicit None values. The
    caller verifies provenance, fixed positions, common scale and reference.
    Empirical counts include ties in both directions. No significance estimate.
    """
    if (type(times) not in (list, tuple) or not 2 <= len(times) <= 128
            or any(type(t) is not int or abs(t) > 10**18 for t in times)
            or any(a >= b for a, b in zip(times, times[1:]))):
        raise ValueError("TIMES")
    if (type(series) is not dict or not 2 <= len(series) <= 4097
            or type(target) is not str or target not in series
            or type(minimum) is not int or not 1 <= minimum <= 4096):
        raise ValueError("INPUT")
    common = []
    for key, values in series.items():
        if (type(key) is not str or not 1 <= len(key) <= 128
                or type(values) not in (list, tuple) or len(values) != len(times)
                or any(v is not None and not _finite(v) for v in values)):
            raise ValueError("SERIES")
        if key != target and None not in values:
            common.append(key)
    if None in series[target] or len(common) < minimum:
        raise ValueError("COVERAGE")
    common.sort()
    epochs, changes = [], []
    for i, value in enumerate(series[target]):
        epochs.append(_stats(value, [series[k][i] for k in common]))
        if i:
            changes.append(_stats(value-series[target][i-1],
                                  [series[k][i]-series[k][i-1] for k in common]))
    return dict(timesUs=list(times), targetId=target, controlIds=common,
                excluded=len(series)-1-len(common), epochs=epochs, changes=changes,
                scientificAcceptance=False, significance=None)
