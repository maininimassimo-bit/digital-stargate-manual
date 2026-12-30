"""Diagnostic fast tracks with one missing prior detection and a fifth match.

Five full, disjoint catalogs of (key, x, y, axis_x, axis_y). Integer microarcsec
in a common tangent plane, nonzero integer axis vectors (either sign), integer
microsecond midpoints. used contains five (x, y) pairs per existing track.
Caller checks frame identity, complete coverage and provenance. No acceptance.
"""
from collections import Counter

from tools.scientific_transients.motion_fifth import _consistent
from tools.scientific_transients.motion_forecast import _bounds, _grid, _near
from tools.scientific_transients.motion_quads import _integer

R = 1_000_000
HOUR = 3_600_000_000


def _fast(x, y, den):
    return (18 * R * den)**2 <= (x*x + y*y) * HOUR**2 <= (30 * R * den)**2


def _aligned(v, axis):
    # cos^2(pi/8) = (2 + sqrt(2)) / 4.
    x, y = v
    a, b = axis
    product = (x*x + y*y) * (a*a + b*b)
    delta = 4 * (x*a + y*b)**2 - 2 * product
    return delta >= 0 and delta**2 >= 2 * product**2


def _fit(rows, t, axes):
    center = sum(t)
    dt = [3*u - center for u in t]
    den = sum(u*u for u in dt)
    xy = [row[1:] for row in rows]
    slope = [sum(u*z for u, z in zip(dt, col)) for col in zip(*xy)]
    velocity = tuple(3*b for b in slope)
    if not _fast(*velocity, den) or not all(_aligned(velocity, axes[k]) for k, _, _ in rows):
        return None

    def position(epoch):
        return tuple(den//3 * sum(col) + (3*epoch - center)*b
                     for col, b in zip(zip(*xy), slope))

    for epoch, point in zip(t, xy):
        if sum((a*den - b)**2 for a, b in zip(point, position(epoch))) > (650_000*den)**2:
            return None
    return position, den, velocity


def _prior(frames, t, axes, grids, spend):
    for missing in range(4):
        a, b, c = epochs = tuple(i for i in range(4) if i != missing)
        dt = t[c] - t[a]
        radius = (30*R*dt + HOUR - 1)//HOUR
        ends = _grid(frames[c], radius, set())
        for first in frames[a]:
            _, x, y = first
            for last in _near(ends, x, y, 1, radius, spend):
                dx, dy = last[1]-x, last[2]-y
                if not _fast(dx, dy, dt):
                    continue
                px = x*dt + dx*(t[b]-t[a])
                py = y*dt + dy*(t[b]-t[a])
                matches = iter(_near(grids[b], px, py, dt, R, spend))
                mid = next(matches, None)
                if mid is None or next(matches, None) is not None:
                    continue
                rows = (first, mid, last)
                fit = _fit(rows, [t[i] for i in epochs], axes)
                if fit is None:
                    continue
                position, den, v = fit
                if not any(_near(grids[missing], *position(t[missing]), den, R, spend)):
                    yield epochs, rows, position(t[4]), den, v


def supplement(catalogs, times, used, *, budget=4_000_000):
    """Return epoch/key tuples. Ambiguity at the middle epoch is a veto."""
    spend = _bounds(budget, 100_000)
    if (type(times) not in (list, tuple) or len(times) != 5
            or not all(_integer(t) for t in times)
            or any(a >= b for a, b in zip(times, times[1:]))):
        raise ValueError("TIMES")
    if type(catalogs) not in (list, tuple) or len(catalogs) != 5:
        raise ValueError("CATALOGS")
    frames, grids, axes, seen = [], [], {}, set()
    for catalog in catalogs:
        if type(catalog) not in (list, tuple) or not 1 <= len(catalog) <= 100_000:
            raise ValueError("COVERAGE")
        frame = []
        for row in catalog:
            if (type(row) not in (list, tuple) or len(row) != 5 or type(row[0]) is not str
                    or not all(_integer(n) for n in row[3:]) or not any(row[3:])):
                raise ValueError("AXIS_ROW")
            axes[row[0]] = row[3:]
            frame.append(row[:3])
        grids.append(_grid(frame, R, seen))
        frames.append(frame)
    if type(used) not in (tuple, list) or len(used) > 100_000:
        raise ValueError("USED")
    excluded = [[] for _ in times]
    for j, track in enumerate(used):
        if type(track) not in (tuple, list) or len(track) != 5:
            raise ValueError("TRACK")
        for i, point in enumerate(track):
            if type(point) not in (tuple, list) or len(point) != 2:
                raise ValueError("POINT")
            excluded[i].append((str(j), *point))
    veto = [_grid(f, 2*R, set()) if f else {} for f in excluded]
    counts, proposals = Counter(), []
    for epochs, rows, prediction, den, v in _prior(frames[:4], times, axes, grids, spend):
        hit = None
        for n, row in enumerate(_near(grids[4], *prediction, den, R, spend)):
            counts[row[0]] += 1
            hit = row if n == 0 else None
        if hit is not None:
            if len(proposals) >= 100_000:
                raise ValueError("LIMIT_NO_PARTIAL")
            proposals.append((epochs + (4,), rows + (hit,), den, v))
    candidates = []
    for epochs, rows, den, v in proposals:
        key = rows[-1][0]
        if counts[key] != 1 or not _aligned(v, axes[key]):
            continue
        if not _consistent([r[1:] for r in rows], [times[i] for i in epochs], den, v):
            continue
        if any(any(_near(veto[i], x, y, 1, 2*R, spend)) for i, (_, x, y) in zip(epochs, rows)):
            continue
        candidates.append(dict(zip(epochs, rows)))
    conflicts = set()
    for i in range(5):
        points = [(str(j), *track[i][1:]) for j, track in enumerate(candidates) if i in track]
        if points:
            grid = _grid(points, 2*R, set())
            for key, x, y in points:
                if any(k != key for k, _, _ in _near(grid, x, y, 1, 2*R, spend)):
                    conflicts.add(int(key))
    return sorted(tuple((i, row[0]) for i, row in track.items())
                  for j, track in enumerate(candidates) if j not in conflicts)
