"""Offline five-epoch motion compensation at a specified reference pixel."""

from math import floor, fsum, isfinite
from typing import NamedTuple


class Stack(NamedTuple):
    samples: tuple
    mean: float
    without_max: float


def _number(value):
    return type(value) in (float, int) and abs(value) <= 1e100 and isfinite(value)


def _weights(coordinate):
    lower = floor(coordinate)
    fraction = coordinate - lower
    yield lower, 1 - fraction
    if fraction:
        yield lower + 1, fraction


def sample(pixel, width, height, times_us, x, y, vx, vy):
    """Sample five registered difference images in increasing time order.

    Coordinates are zero-based pixel centers at epoch 3. Velocities are
    pixels/minute in image axes. pixel(epoch, column, row) returns a finite
    built-in number or None for an invalid pixel. No extrapolation or
    renormalization across missing data. Input images must already be on
    a common intensity scale. A result is a diagnostic, not a detection.
    """
    if not callable(pixel):
        raise ValueError("PIXEL_READER")
    if any(type(n) is not int or not 1 <= n <= 2**31 for n in (width, height)):
        raise ValueError("IMAGE_SIZE")
    if (type(times_us) not in (tuple, list) or len(times_us) != 5
            or any(type(t) is not int or abs(t) >= 2**63 for t in times_us)
            or any(a >= b for a, b in zip(times_us, times_us[1:]))):
        raise ValueError("EPOCHS")
    if not all(map(_number, (x, y, vx, vy))):
        raise ValueError("GEOMETRY")
    if not (0 <= x <= width - 1 and 0 <= y <= height - 1):
        return None
    samples = []
    times = tuple(times_us)
    for index, timestamp in enumerate(times):
        minutes = (timestamp - times[2]) / 60_000_000
        u, v = x + vx * minutes, y + vy * minutes
        if not (0 <= u <= width - 1 and 0 <= v <= height - 1):
            return None
        terms = []
        for column, wx in _weights(u):
            for row, wy in _weights(v):
                value = pixel(index, column, row)
                if value is None:
                    return None
                if not _number(value):
                    raise ValueError("PIXEL_VALUE")
                terms.append(value * wx * wy)
        samples.append(fsum(terms))
    # Drop exactly one maximum, including when multiple samples tie.
    return Stack(tuple(samples), fsum(samples) / 5, fsum(sorted(samples)[:4]) / 4)
