"""Offline two-source diagnostics for unfiltered detector samples."""

import math
from typing import NamedTuple

from .detector_shape import _residual


class Blend(NamedTuple):
    single: float
    target: float
    neighbor: float
    inflation: float


def _number(value):
    if (type(value) not in (int, float) or abs(value) > 1e100
            or not math.isfinite(value)):
        raise ValueError("invalid number")
    return float(value)


def _vector(seq, size):
    if type(seq) not in (tuple, list) or len(seq) != size:
        raise ValueError("invalid dimensions")
    return seq


def _profile(center, sigma, limit):
    def axis(offset):
        if abs(offset) > limit:
            raise ValueError("center outside supported region")
        edges = [math.erf((k - .5 - offset) / (math.sqrt(2) * sigma))
                 for k in range(-4, 6)]
        return [(b - a) / 2 for a, b in zip(edges, edges[1:])]

    x, y = map(_number, _vector(center, 2))
    xs, ys = axis(x), axis(y)
    return _residual(tuple(i * j for j in ys for i in xs))


def _dot(a, b):
    return math.fsum(i * j for i, j in zip(a, b))


def measure_blend(image, usable, *, target, neighbor, sigma):
    """Fit signed total fluxes and a background plane on a complete 9x9 grid.

    Centers are (column, row) offsets from the middle pixel, up to 0.5
    for target and 2 for neighbor. Both share a pixel-integrated Gaussian
    with sigma in [0.25, 4] pixels. True means usable. Return None for
    masked data or near-collinear profiles. Single omits the neighbor.
    Inflation is the ratio of target standard errors for independent
    equal-variance noise. No significance or classification is inferred.
    """
    sigma = _number(sigma)
    if not .25 <= sigma <= 4:
        raise ValueError("unsupported width")
    a = _profile(target, sigma, .5)
    b = _profile(neighbor, sigma, 2)
    flags = [v for row in _vector(usable, 9) for v in _vector(row, 9)]
    if any(type(v) is not bool for v in flags):
        raise ValueError("invalid mask")
    pixels = tuple(v for row in _vector(image, 9) for v in _vector(row, 9))
    if not all(flags):
        return None
    data = _residual(tuple(map(_number, pixels)))
    aa, bb, ab = _dot(a, a), _dot(b, b), _dot(a, b)
    # Remove the neighbor before projecting the target (partial regression).
    orth = tuple(i - ab / bb * j for i, j in zip(a, b))
    power = _dot(orth, orth)
    if power <= aa * 1e-8:
        return None
    flux = _dot(data, orth) / power
    return Blend(_dot(data, a) / aa, flux, (_dot(data, b) - ab * flux) / bb,
                 math.sqrt(aa / power))
