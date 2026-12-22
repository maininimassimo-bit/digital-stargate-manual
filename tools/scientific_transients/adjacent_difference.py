"""Spatial correlation within the signed difference of two detector frames."""

from dataclasses import dataclass
from math import sqrt
from struct import iter_unpack


@dataclass(frozen=True)
class NeighborStats:
    pairs: int
    cross: int
    first: int
    second: int

    @property
    def correlation(self):
        """Pearson r, or None for insufficient support or a constant endpoint."""
        if self.pairs < 2 or not self.first or not self.second:
            return None
        return self.cross / sqrt(self.first * self.second)


class _Accumulator:
    def __init__(self):
        self.n = self.x = self.y = self.xx = self.xy = self.yy = 0

    def add(self, a, b):
        self.n += 1
        self.x += a
        self.y += b
        self.xx += a * a
        self.xy += a * b
        self.yy += b * b

    def result(self):
        return NeighborStats(self.n, self.n * self.xy - self.x * self.y,
                             self.n * self.xx - self.x**2, self.n * self.yy - self.y**2)


def adjacent_difference(left, right, width, height, region=None):
    """Return horizontal and vertical stats, previous pixel first, without wrapping."""
    if (type(width) is not int or type(height) is not int
            or not 1 <= width <= 100000 or not 1 <= height <= 100000
            or not 2 <= width * height <= 5944320):
        raise ValueError("GEOMETRY")
    if any(type(data) is not bytes or len(data) != 2 * width * height
           for data in (left, right)):
        raise ValueError("PAYLOAD")
    if region is None:
        region = (0, 0, width, height)
    if type(region) is not tuple or len(region) != 4 or any(type(i) is not int for i in region):
        raise ValueError("REGION")
    x, y, w, h = region
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > width or y + h > height or w * h < 2:
        raise ValueError("REGION")
    horizontal, vertical = _Accumulator(), _Accumulator()
    above = None
    for row in range(y, y + h):
        start = 2 * (row * width + x)
        end = start + 2 * w
        a = iter_unpack("<H", left[start:end])
        b = iter_unpack("<H", right[start:end])
        line = [u - v for (u,), (v,) in zip(a, b, strict=True)]
        for col in range(1, w):
            horizontal.add(line[col - 1], line[col])
        if above is not None:
            for first, second in zip(above, line, strict=True):
                vertical.add(first, second)
        above = line
    return horizontal.result(), vertical.result()
