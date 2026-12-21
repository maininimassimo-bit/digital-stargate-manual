"""Independent arithmetic reference for paired little-endian uint16 images."""

from dataclasses import dataclass
from fractions import Fraction
from struct import iter_unpack


@dataclass(frozen=True)
class Moments:
    samples: int
    total: int
    squares: int
    minimum: int
    maximum: int
    mean: Fraction
    sample_variance: Fraction


def _result(n, total, squares, minimum, maximum):
    return Moments(n, total, squares, minimum, maximum,
                   Fraction(total, n * 65535),
                   Fraction(n * squares - total * total, n * (n - 1) * 65535**2))


def pair_moments(left, right, width, height, region=None):
    """Return left, right and signed left-minus-right moments for one region.

    Inputs are uncompressed row-major payload bytes, without XISF headers.
    Region is a zero-based (x, y, width, height) tuple or None for full frame.
    All samples contribute. The sums and extrema are in integer code units.
    The mean and sample variance use normalized units and exact fractions.
    """
    if (type(width) is not int or type(height) is not int
            or not 1 <= width <= 100000 or not 1 <= height <= 100000
            or not 2 <= width * height <= 5944320):
        raise ValueError("GEOMETRY")
    if any(type(b) is not bytes or len(b) != 2 * width * height for b in (left, right)):
        raise ValueError("PAYLOAD")
    if region is None:
        region = (0, 0, width, height)
    if type(region) is not tuple or len(region) != 4 or any(type(i) is not int for i in region):
        raise ValueError("REGION")
    x, y, w, h = region
    if (min(x, y) < 0 or min(w, h) <= 0 or x + w > width or y + h > height or w * h < 2):
        raise ValueError("REGION")
    totals = [0] * 3
    squares = [0] * 3
    minima = [65535] * 3
    maxima = [-65535] * 3
    for row in range(y, y + h):
        start = 2 * (row * width + x)
        end = start + 2 * w
        a = iter_unpack("<H", left[start:end])
        b = iter_unpack("<H", right[start:end])
        for (u,), (v,) in zip(a, b, strict=True):
            for i, value in enumerate((u, v, u - v)):
                totals[i] += value
                squares[i] += value * value
                if value < minima[i]:
                    minima[i] = value
                if value > maxima[i]:
                    maxima[i] = value
    return tuple(_result(w*h, *axis) for axis in zip(totals, squares, minima, maxima))
