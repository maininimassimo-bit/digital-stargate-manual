"""Offline single-night track hypotheses with at most one omitted catalog."""
from dataclasses import dataclass
from itertools import combinations

from .motion_forecast import _bounds, _grid, _near
from .motion_quads import _integer


@dataclass(frozen=True)
class NightTrack:
    epochs: tuple[int, ...]
    keys: tuple[str, ...]
    maximal: bool


def _consistent(points, times, tolerance):
    # Compare squared residuals in the common integer denominator.
    n = len(points)
    total = sum(times)
    squared = sum(t*t for t in times)
    den = n*squared - total*total
    fit = []
    for axis in (1, 2):
        s = sum(p[axis] for p in points)
        st = sum(p[axis]*t for p, t in zip(points, times))
        fit.append((squared*s - total*st, n*st - total*s))
    for p, t in zip(points, times):
        if sum((value*den - a - b*t)**2 for value, (a, b) in zip(p[1:], fit)) > (den*tolerance)**2:
            return False
    return True


def link_night(frames, times, *, budget=4_000_000, limit=100_000):
    """Search five to eight complete catalogs on a common tangent plane.

    Each row is (globally unique key, x, y) in integer microarcseconds.
    Times are increasing integer microsecond midpoints. A maximal track is
    not a strict subset of any returned track. Overlaps remain possible.
    """
    spend = _bounds(budget, limit)
    if type(frames) not in (tuple, list) or not 5 <= len(frames) <= 8:
        raise ValueError('FRAMES')
    n = len(frames)
    if (type(times) not in (tuple, list) or len(times) != n
            or not all(_integer(t) for t in times)
            or any(t >= u for t, u in zip(times, times[1:]))):
        raise ValueError('TIMES')
    seen = set()
    grids = [_grid(frame, 2_000_000, seen) for frame in frames]
    ends = {k: _grid(frames[k], 90_000_000, set()) for k in (n-2, n-1)}
    tracks = []
    subsets = set()
    for size in (n, n-1):
        for epochs in combinations(range(n), size):
            first, last = epochs[0], epochs[-1]
            rel = tuple(times[i] - times[first] for i in epochs)
            den = rel[-1]
            for start in frames[first]:
                spend()
                _, x, y = start
                for end in _near(ends[last], x, y, 1, 90_000_000, spend, 8_000_000):
                    points = [start]
                    for k, t in zip(epochs[1:-1], rel[1:-1]):
                        px = x*(den-t) + end[1]*t
                        py = y*(den-t) + end[2]*t
                        hits = _near(grids[k], px, py, den, 2_000_000, spend)
                        one = next(hits, None)
                        if one is None or next(hits, None) is not None:
                            break
                        points.append(one)
                    else:
                        points.append(end)
                        if not _consistent(points, rel, 2_000_000):
                            continue
                        if len(tracks) >= limit:
                            raise ValueError('OUTPUT_NO_PARTIAL')
                        keys = tuple(p[0] for p in points)
                        tracks.append(NightTrack(epochs, keys, keys not in subsets))
                        if size == n:
                            subsets.update(combinations(keys, n-1))
    return tuple(sorted(tracks, key=lambda t: (t.epochs, t.keys)))
