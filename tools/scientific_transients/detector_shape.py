"""Offline shape comparison on an unfiltered detector cutout."""

import math
from typing import NamedTuple


class Contrast(NamedTuple):
    stellar: float
    impulse: float


_AXIS = range(-4, 5)
_GRID = tuple((x, y) for y in _AXIS for x in _AXIS)


def _residual(values):
    # Constant, x and y are mutually orthogonal on this complete square.
    mean = math.fsum(values) / 81
    dx = math.fsum(v*x for v, (x, y) in zip(values, _GRID)) / 540
    dy = math.fsum(v*y for v, (x, y) in zip(values, _GRID)) / 540
    return tuple(v - mean - dx*x - dy*y for v, (x, y) in zip(values, _GRID))


def _unit(values):
    residual = _residual(values)
    norm = math.hypot(*residual)
    if not norm or not math.isfinite(norm):
        raise ValueError("degenerate template")
    return tuple(v / norm for v in residual)


_IMPULSES = tuple(_unit(tuple(float(x == i and y == j) for x, y in _GRID))
                  for i in (-1, 0, 1) for j in (-1, 0, 1))


def _profiles(offset, sigma):
    scale = math.sqrt(2) * sigma
    for shift in (-.75, 0, .75):
        edges = [math.erf((k - .5 - offset - shift) / scale) for k in range(-4, 6)]
        yield tuple((b-a)/2 for a, b in zip(edges, edges[1:]))


def shape_contrast(image, *, dx, dy, sigma):
    """Compare positive projections after subtracting a local plane.

    Supply a complete, unmasked 9x9 list or tuple of rows before smoothing.
    dx and dy are predicted column and row offsets from the central pixel,
    in [-0.5, 0.5]. sigma is the Gaussian standard deviation in pixels [0.25, 4].
    Each score is the largest projection over nine templates, in input
    units. Neither a probability nor an automatic rejection criterion.
    """
    def number(x):
        if type(x) not in (int, float) or abs(x) > 1e100 or not math.isfinite(x):
            raise ValueError("invalid number")
        return float(x)

    def nine(seq):
        if type(seq) not in (list, tuple) or len(seq) != 9:
            raise ValueError("expected complete 9x9 cutout")
        return seq

    dx, dy, sigma = map(number, (dx, dy, sigma))
    if max(abs(dx), abs(dy)) > .5 or not .25 <= sigma <= 4:
        raise ValueError("invalid offset or unsupported width")
    data = _residual(tuple(number(v) for row in nine(image) for v in nine(row)))

    def score(template):
        return max(0., math.fsum(a*b for a, b in zip(data, template)))

    stars = (_unit(tuple(px*py for py in ys for px in xs))
             for xs in _profiles(dx, sigma) for ys in _profiles(dy, sigma))
    return Contrast(max(map(score, stars)), max(map(score, _IMPULSES)))
