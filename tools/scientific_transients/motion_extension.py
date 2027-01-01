"""Offline extension of every maximal single-night hypothesis to one later frame."""

from collections import Counter
from dataclasses import dataclass

from .motion_forecast import _bounds, _grid, _near
from .motion_night import NightTrack, link_night
from .motion_quads import _integer


@dataclass(frozen=True)
class Extension:
    track: NightTrack
    shared_input: tuple[str, ...]
    matches: tuple[str, ...]
    shared_matches: tuple[str, ...]


def _projection(track, positions, times, target):
    # Evaluate an equal-weight linear fit without rounding either coordinate.
    origin = times[track.epochs[0]]
    ts = [times[i] - origin for i in track.epochs]
    n = len(ts)
    total = sum(ts)
    squares = sum(t*t for t in ts)
    u = target - origin
    weights = [squares - total*u + (n*u - total)*t for t in ts]
    x, y = (sum(w * positions[k][axis] for w, k in zip(weights, track.keys))
            for axis in (0, 1))
    return x, y, n*squares - total*total


def extend_night(frames, times, later, target, *, budget=4_000_000, limit=100_000):
    """Report conflicts without assigning detections or updating the fitted tracks.

    Inputs follow motion_night.link_night. Target is strictly later. Separate
    budget and limit apply to each of the linking and extension stages.
    """
    tracks = link_night(frames, times, budget=budget, limit=limit)
    if not _integer(target) or target <= times[-1]:
        raise ValueError('TARGET')
    positions = {key: (x, y) for frame in frames for key, x, y in frame}
    radius = 2_000_000
    grid = _grid(later, radius, set(positions))
    spend = _bounds(budget, limit)
    counts = Counter()
    claims = Counter()
    pairs = []
    for track in tracks:
        if not track.maximal:
            continue
        counts.update(track.keys)
        x, y, den = _projection(track, positions, times, target)
        matches = []
        for key, _, _ in _near(grid, x, y, den, radius, spend):
            if limit == 0:
                raise ValueError('OUTPUT_NO_PARTIAL')
            limit -= 1
            matches.append(key)
            claims[key] += 1
        pairs.append((track, tuple(sorted(matches))))
    return tuple(Extension(track, tuple(k for k in track.keys if counts[k] > 1),
                           hits, tuple(k for k in hits if claims[k] > 1))
                 for track, hits in pairs)
