"""F06 offline diagnostic of spatial change within a dark-matched flat pair."""

from fractions import Fraction
from struct import iter_unpack
from typing import NamedTuple


class Illumination(NamedTuple):
    global_contrast: Fraction
    tiles: tuple[Fraction, ...]
    spread: Fraction


def _contrast(a, b):
    if min(a, b) <= 0:
        raise ValueError("NET_SIGNAL")
    return Fraction(2 * (a - b), a + b)


def illumination(flat_a, flat_b, dark_a, dark_b, width, height):
    """Signed global contrast and 4x4 local contrasts, row-major, in fractions.

    Every buffer is a complete, aligned, little-endian uint16 image. Darks
    match the corresponding flats. The caller validates these assumptions.
    No masking, weighting by quality, thresholding or correction.
    """
    if (any(type(n) is not int or not 4 <= n <= 100_000 for n in (width, height))
            or width * height > 5_944_320):
        raise ValueError("GEOMETRY")
    planes = (flat_a, flat_b, dark_a, dark_b)
    if any(type(p) is not bytes or len(p) != 2 * width * height for p in planes):
        raise ValueError("PAYLOAD")
    sums = []
    for plane in planes:
        totals = [0] * 16
        values = iter_unpack("<H", plane)
        for y in range(height):
            start = 4 * (4 * y // height)
            for x in range(width):
                code = next(values)[0]
                if code in (0, 65535):
                    raise ValueError("ENDPOINT")
                totals[start + 4 * x // width] += code
        sums.append(totals)
    left = [a - d for a, d in zip(sums[0], sums[2])]
    right = [b - d for b, d in zip(sums[1], sums[3])]
    tiles = tuple(_contrast(a, b) for a, b in zip(left, right))
    return Illumination(_contrast(sum(left), sum(right)), tiles, max(tiles) - min(tiles))
