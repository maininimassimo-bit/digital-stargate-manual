"""F06 exploratory prediction errors on paired, normalized flat maps."""

from math import fsum, isfinite, sqrt
from statistics import median
from typing import NamedTuple


class Residuals(NamedTuple):
    median_percent: float
    p95_percent: float
    quadrant_medians: tuple


def _validate(grid):
    if (type(grid) not in (tuple, list) or len(grid) != 33
            or any(type(row) not in (tuple, list) or len(row) != 43 for row in grid)):
        raise ValueError("GRID")
    for row in grid:
        for value in row:
            if (type(value) not in (int, float) or not 1e-6 <= value <= 1e6
                    or not isfinite(value)):
                raise ValueError("NORMALIZED_TILE")


def _dot(a, b):
    return fsum(x*y for x, y in zip(a, b, strict=True))


def _project(train, truth, test):
    # Reorthogonalize each column on training rows only. Apply the same
    # changes of basis to the evaluation rows without using their targets.
    basis = []
    pred = [0.0]*len(test)
    for col, future in zip(zip(*train), zip(*test), strict=True):
        norm = sqrt(_dot(col, col))
        for _ in range(2):
            for q, extrap in basis:
                c = _dot(col, q)
                col = [x-c*y for x, y in zip(col, q)]
                future = [x-c*y for x, y in zip(future, extrap)]
        scale = sqrt(_dot(col, col))
        if scale <= 1e-10*norm:
            raise ValueError("DEGENERATE_TRAINING")
        q = [x/scale for x in col]
        extrap = [x/scale for x in future]
        basis.append((q, extrap))
        c = _dot(q, truth)
        pred = [x+c*y for x, y in zip(pred, extrap)]
        if len(basis) in (1, 2, 4):
            if any(not isfinite(x) or x <= 0 for x in pred):
                raise ValueError("INVALID_PREDICTION")
            yield pred


def compare_flat_maps(first, second):
    """Report gain, gain+offset and gain+offset+plane, in that order.

    Each input is a 33 by 43 map of dimensionless positive tile medians.
    Exclude the central axes. Each quadrant is scored using the other
    three for fitting. No transforms or calibrated pixels are exported.
    """
    _validate(first)
    _validate(second)
    rows = []
    for i, y in enumerate(range(-16, 17)):
        for j, x in enumerate(range(-21, 22)):
            if x and y:
                fold = int(x > 0) + 2*int(y > 0)
                rows.append((fold, (first[i][j], 1., x/21, y/16), second[i][j]))
    errors = [[], [], []]
    for k in range(4):
        train, truth = zip(*[(x, y) for f, x, y in rows if f != k])
        test, actual = zip(*[(x, y) for f, x, y in rows if f == k])
        for groups, pred in zip(errors, _project(train, truth, test), strict=True):
            groups.append([100*abs(p/a-1) for p, a in zip(pred, actual, strict=True)])
    result = []
    for groups in errors:
        ordered = sorted(e for group in groups for e in group)
        # Linear interpolation at 0.95 * (1344 - 1) = 1275.85.
        p95 = 0.15*ordered[1275] + 0.85*ordered[1276]
        result.append(Residuals(median(ordered), p95, tuple(map(median, groups))))
    return tuple(result)
