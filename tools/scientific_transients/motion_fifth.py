"""Offline confirmation of disjoint four-epoch candidates on a withheld fifth frame.

Inputs are preselected tracks of four (key, x, y) rows in one tangent plane
(microarcseconds), five increasing exposure midpoints (microseconds) and an
unfiltered fifth catalog. Caller verifies exposure provenance, disjointness
of excluded rows and independent prediction before reading that catalog.
Returns diagnostic associations only. No scientific acceptance or identity.
"""

from collections import Counter

from tools.scientific_transients.motion_forecast import _bounds, _grid, _near
from tools.scientific_transients.motion_quads import _integer


def _fit(track, times):
    # Center times without rounding. Each position and velocity shares den.
    t = times[:4]
    centered = [4 * u - sum(t) for u in t]
    den = sum(u * u for u in centered)
    points = [row[1:] for row in track]
    sums = [sum(axis) for axis in zip(*points)]
    slopes = [sum(u * x for u, x in zip(centered, axis)) for axis in zip(*points)]

    def position(epoch):
        return tuple((den // 4) * s + (4 * epoch - sum(t)) * b
                     for s, b in zip(sums, slopes))

    velocity = tuple(4 * b for b in slopes)
    speed2 = sum(v * v for v in velocity) * 3_600_000_000**2
    if not (3_000_000 * den)**2 <= speed2 <= (30_000_000 * den)**2:
        return None
    for epoch, xy in zip(t, points):
        if sum((a * den - b)**2 for a, b in zip(xy, position(epoch))) > (650_000 * den)**2:
            return None
    return position(times[4]), den, velocity


def _consistent(points, times, den, velocity):
    norm = sum(v * v for v in velocity)
    for i, (a, b) in enumerate(zip(points, points[1:])):
        step = 2 * den * sum((y - x) * v for x, y, v in zip(a, b, velocity))
        expected = norm * (times[i + 1] - times[i])
        if not expected <= step <= 3 * expected:
            return False
    return True


def associate(tracks, times, fifth, *, budget=4_000_000):
    """Reject ambiguous matches before checking projected step ratios [0.5, 1.5]."""
    spend = _bounds(budget, 100_000)
    if (type(times) not in (list, tuple) or len(times) != 5
            or not all(_integer(t) for t in times)
            or any(a >= b for a, b in zip(times, times[1:]))):
        raise ValueError("TIMES")
    if type(tracks) not in (list, tuple) or len(tracks) > 25_000:
        raise ValueError("TRACKS")
    seen = set()
    forecasts = []
    for track in tracks:
        if type(track) not in (list, tuple) or len(track) != 4:
            raise ValueError("TRACK")
        _grid(track, 1, seen)
        fit = _fit(track, times)
        if fit is not None:
            forecasts.append((track, fit))
    radius = 1_000_000
    catalog = _grid(fifth, radius, seen)
    counts = Counter()
    unique = []
    for track, (xy, den, velocity) in forecasts:
        hits = 0
        for row in _near(catalog, *xy, den, radius, spend):
            counts[row[0]] += 1
            hits += 1
            candidate = row
        if hits == 1:
            unique.append((track, den, velocity, candidate))
    result = []
    for track, den, velocity, row in unique:
        points = [p[1:] for p in track] + [row[1:]]
        if counts[row[0]] == 1 and _consistent(points, times, den, velocity):
            result.append(tuple(p[0] for p in track) + (row[0],))
    return sorted(result)
