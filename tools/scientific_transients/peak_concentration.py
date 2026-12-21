"""Offline peak concentration measurements for four associated image stamps."""

from math import fsum, isfinite
from statistics import median
from typing import NamedTuple


class Concentration(NamedTuple):
    fractions: tuple
    median_fraction: float


def _finite(value):
    return type(value) in (float, int) and abs(value) <= 1e100 and isfinite(value)


def _square(table):
    return (type(table) in (list, tuple) and len(table) == 13
            and all(type(row) in (list, tuple) and len(row) == 13 for row in table))


def peak_fraction(stamp, valid, saturation):
    """Return max positive excess / total positive excess, or None if unusable."""
    if not _finite(saturation):
        raise ValueError("SATURATION")
    if not _square(stamp) or not _square(valid):
        raise ValueError("SHAPE")
    if any(type(flag) is not bool for row in valid for flag in row):
        raise ValueError("MASK")
    if any(not _finite(p) for row in stamp for p in row):
        raise ValueError("PIXEL")
    if not all(all(row) for row in valid) or any(max(row) >= saturation for row in stamp):
        return None

    sky = median(stamp[y][x] for y in range(13) for x in range(13)
                 if (x - 6)**2 + (y - 6)**2 >= 30)
    excess = [max(0.0, p - sky) for row in stamp for p in row]
    total = fsum(excess)
    if total == 0:
        return None
    return max(excess) / total


def four_epoch_concentration(measurements):
    """Combine four (stamp, valid, saturation) triples, requiring all four."""
    if (type(measurements) not in (tuple, list) or len(measurements) != 4
            or any(type(m) not in (tuple, list) or len(m) != 3 for m in measurements)):
        raise ValueError("FOUR_EPOCHS")
    fractions = tuple(peak_fraction(*m) for m in measurements)
    if None in fractions:
        return None
    return Concentration(fractions, median(fractions))
