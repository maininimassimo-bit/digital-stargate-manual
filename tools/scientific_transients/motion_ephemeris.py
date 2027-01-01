"""Offline spherical comparisons against a supplied, time-aligned candidate set."""
import math
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Comparison:
    track: str
    candidate: str
    residuals: tuple[float | None, ...]
    within_radius: bool
    multiple_candidates: bool
    shared_candidate: bool


def _separation(a, b):
    # Vincenty formula on a unit sphere, stable near coincidence and antipodes.
    ra, dec = a
    rb, other = b
    delta = math.radians(math.remainder(ra - rb, 360))
    p, q = math.radians(dec), math.radians(other)
    s, c = math.sin(p), math.cos(p)
    u, v = math.sin(q), math.cos(q)
    if abs(dec) == 90:
        c = 0.
    if abs(other) == 90:
        v = 0.
    east = v * math.sin(delta)
    north = c*u - s*v*math.cos(delta)
    dot = s*u + c*v*math.cos(delta)
    return math.degrees(math.atan2(math.hypot(east, north), dot)) * 3600


def _series(items, times, allow_missing):
    result = {}
    for item in items:
        if type(item) is not tuple or len(item) != 2:
            raise ValueError('SERIES')
        key, rows = item
        if (type(key) is not str or not 1 <= len(key) <= 128 or key in result
                or type(rows) not in (list, tuple) or len(rows) != len(times)):
            raise ValueError('SERIES')
        values = []
        for t, row in zip(times, rows):
            if (type(row) is not tuple or len(row) != 2
                    or type(row[0]) is not int or row[0] != t):
                raise ValueError('EPOCH')
            point = row[1]
            if point is None and allow_missing:
                values.append(None)
                continue
            if (type(point) is not tuple or len(point) != 2
                    or any(type(x) not in (int, float) for x in point)
                    or not 0 <= point[0] < 360 or not -90 <= point[1] <= 90):
                raise ValueError('COORDINATES')
            values.append(point)
        if len(values) - values.count(None) < 4:
            raise ValueError('SUPPORT')
        result[key] = values
    return result


def compare_sky(times, tracks, candidates):
    """Keep every pair, including misses. No ranking or identification."""
    if (type(times) not in (list, tuple) or not 4 <= len(times) <= 128
            or any(type(t) is not int or abs(t) > 10**16 for t in times)
            or any(a >= b for a, b in zip(times, times[1:]))):
        raise ValueError('TIMES')
    if (any(type(x) not in (list, tuple) or not 1 <= len(x) <= 4096
            for x in (tracks, candidates))
            or len(tracks)*len(candidates)*len(times) > 1_000_000):
        raise ValueError('BOUNDS')
    observations = _series(tracks, times, True)
    predictions = _series(candidates, times, False)
    pairs = []
    by_track = Counter()
    by_candidate = Counter()
    for key in sorted(observations):
        for name in sorted(predictions):
            errors = tuple(None if a is None else _separation(a, b)
                           for a, b in zip(observations[key], predictions[name]))
            close = all(e is None or e <= 2. for e in errors)
            if close:
                by_track[key] += 1
                by_candidate[name] += 1
            pairs.append((key, name, errors, close))
    return tuple(Comparison(k, n, errors, close, close and by_track[k] > 1,
                            close and by_candidate[n] > 1)
                 for k, n, errors, close in pairs)
