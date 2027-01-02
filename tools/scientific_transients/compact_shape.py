"""Offline sensitivity of stellar shape scores to compact detector defects."""

import math
from functools import lru_cache
from itertools import product
from typing import NamedTuple

from .detector_shape import _AXIS, _GRID, _IMPULSES, _residual, _unit


class ShapeMargins(NamedTuple):
    simple: float
    compact65: float
    compact90: float
    narrow_star: float


def _compact(width):
    shifts = (-.5, -.25, 0, .25, .5)
    return tuple(_unit(tuple(
        math.exp(-((x-u)**2 + (y-v)**2) / (2*width**2))
        if max(abs(x), abs(y)) <= 1 else 0. for x, y in _GRID
    )) for u, v in product(shifts, repeat=2))


def _simple():
    yield from _IMPULSES
    for i, j in product((-1, 0, 1), repeat=2):
        yield _unit(tuple(float(abs(x-i)+abs(y-j) <= 1) for x, y in _GRID))
        yield _unit(tuple(float(max(abs(x-i), abs(y-j)) <= 1) for x, y in _GRID))
    for i, j in product((-1, 0), repeat=2):
        yield _unit(tuple(float(i <= x <= i+1 and j <= y <= j+1) for x, y in _GRID))


_SIMPLE = tuple(_simple())
_SMALL = _compact(.65)
_WIDE = _compact(.90)


@lru_cache(maxsize=24)
def _stars(fwhm):
    # Integrated Gaussian and 5x5 subpixel quadrature for Moffat beta 3.5.
    shifts = tuple(i/4 for i in range(-5, 6))
    scale = math.sqrt(2)*fwhm/2.355
    alpha2 = fwhm**2 / (4*(2**(1/3.5)-1))
    axes = {}
    offsets = {}
    for u in shifts:
        edges = [math.erf((k-.5-u)/scale) for k in range(-4, 6)]
        axes[u] = tuple((b-a)/2 for a, b in zip(edges, edges[1:]))
        offsets[u] = {x: tuple((x-u+i/5)**2 for i in range(-2, 3)) for x in _AXIS}
    bank = []
    for u, v in product(shifts, repeat=2):
        bank.append(_unit(tuple(a*b for b in axes[v] for a in axes[u])))
        bank.append(_unit(tuple(math.fsum(
            (1+(a+b)/alpha2)**-3.5 for a in offsets[u][x] for b in offsets[v][y]
        ) for x, y in _GRID)))
    return tuple(bank)


def _number(value):
    if type(value) not in (int, float) or abs(value) > 1e100 or not math.isfinite(value):
        raise ValueError("invalid scalar")
    return float(value)


def _nine(row):
    if type(row) not in (tuple, list) or len(row) != 9:
        raise ValueError("expected complete 9x9 cutout")
    return row


def compact_margins(image, *, fwhm):
    """Compare positive squared projections in detector units squared.

    Use a complete unfiltered, unmasked and unsaturated 9x9 cutout centered
    at the nearest pixel. FWHM in pixels. After removing a plane, compare
    stellar templates with impulses, squares, crosses and blocks. Then add
    truncated 3x3 profiles of sigma .65 and .90 cumulatively to the defect
    bank. The last score also allows stars at 90% of the supplied FWHM.
    Positive favors stellar shape. Values near zero are inconclusive.
    Scores do not establish a detection, probability or veto.
    """
    width = _number(fwhm)
    if not 1 <= width <= 8:
        raise ValueError("unsupported FWHM")
    data = _residual(tuple(_number(v) for row in _nine(image) for v in _nine(row)))

    def power(bank):
        return max(0., max(math.fsum(a*b for a, b in zip(data, t)) for t in bank))**2

    star = power(_stars(width))
    simple = power(_SIMPLE)
    small = max(simple, power(_SMALL))
    wide = max(small, power(_WIDE))
    return ShapeMargins(star-simple, star-small, star-wide,
                        max(star, power(_stars(.9*width)))-wide)


def pooled_margins(exposures):
    """Sum raw margins for one source across distinct comparable exposures.

    Each entry is (positive exposure ID, cutout, FWHM). Caller verifies
    registration, common flux units and masks. No noise reweighting.
    """
    if type(exposures) not in (tuple, list) or len(exposures) < 2:
        raise ValueError("multiple exposures required")
    scores = {}
    for row in exposures:
        if type(row) not in (tuple, list) or len(row) != 3:
            raise ValueError("invalid exposure")
        key, image, width = row
        if type(key) is not int or key <= 0 or key in scores:
            raise ValueError("invalid or duplicate exposure ID")
        scores[key] = compact_margins(image, fwhm=width)
    return ShapeMargins(*map(math.fsum, zip(*scores.values())))
