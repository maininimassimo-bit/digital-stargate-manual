"""Join detections to time-tagged ephemerides only after blind forward matching."""
import math
from dataclasses import dataclass

from .motion_ephemeris import Comparison, compare_sky
from .motion_extension import _projection, extend_night
from .motion_forecast import _bounds, _grid, _near
from .motion_quads import _integer


@dataclass(frozen=True)
class ForwardSupport:
    track: str
    candidate: str
    later_epochs: int
    measured: int
    within_radius: int


@dataclass(frozen=True)
class Followup:
    detections: tuple[tuple[str | None, ...], ...]
    comparisons: tuple[Comparison, ...]
    forward: tuple[ForwardSupport, ...]


def _local(point):
    if (type(point) is not tuple or len(point) != 2
            or any(type(x) not in (int, float) for x in point)
            or not 0 <= point[0] < 360 or not -75 <= point[1] <= 75):
        raise ValueError('LOCAL_SKY')
    return point


def followup(catalogs, initial, center, candidates):
    """Use the first detection key to reference each unshared maximal track."""
    if (type(catalogs) not in (list, tuple) or type(initial) is not int
            or not 5 <= initial <= 8 or not 1 <= len(catalogs)-initial <= 8):
        raise ValueError('SPAN')
    ra, dec = _local(center)
    scale = math.cos(math.radians(dec))*3600
    positions = {}
    frames = []
    times = []
    for item in catalogs:
        if type(item) is not tuple or len(item) != 2:
            raise ValueError('CATALOG')
        t, rows = item
        if not _integer(t) or (times and t <= times[-1]):
            raise ValueError('TIME')
        times.append(t)
        if type(rows) not in (list, tuple) or not 1 <= len(rows) <= 10000:
            raise ValueError('ROWS')
        plane = []
        for row in rows:
            if type(row) is not tuple or len(row) != 2:
                raise ValueError('ROW')
            key, point = row
            if type(key) is not str or not 1 <= len(key) <= 128 or key in positions:
                raise ValueError('KEY')
            a, d = _local(point)
            if abs(a-ra) > 1 or abs(d-dec) > .25:
                raise ValueError('FIELD')
            plane.append((key, round((a-ra)*scale*1e6), round((d-dec)*3600*1e6)))
            positions[key] = point
        frames.append(plane)

    paths = {}
    grids = [_grid(frame, 2_000_000, set()) for frame in frames[:initial]]
    xy = {k: (x, y) for frame in frames[:initial] for k, x, y in frame}
    spend = _bounds(4_000_000, 4096)
    for i in range(initial, len(times)):
        extensions = extend_night(frames[:initial], times[:initial], frames[i], times[i])
        if not extensions or len(extensions) > 4096:
            raise ValueError('TRACK_COUNT')
        for ext in extensions:
            if ext.shared_input or ext.shared_matches or len(ext.matches) > 1:
                raise ValueError('AMBIGUOUS_FIELD')
            track = ext.track
            if i == initial:
                # link_night may omit an epoch because it had two possible hits.
                for j in set(range(initial)).difference(track.epochs):
                    x, y, den = _projection(track, xy, times[:initial], times[j])
                    hits = _near(grids[j], x, y, den, 2_000_000, spend)
                    if next(hits, None) and next(hits, None):
                        raise ValueError('AMBIGUOUS_FIELD')
                path = [None]*len(times)
                for epoch, key in zip(track.epochs, track.keys, strict=True):
                    path[epoch] = key
                paths[track] = path
            if ext.matches:
                paths[track][i] = ext.matches[0]
    ordered = tuple(tuple(paths[k]) for k in sorted(paths, key=lambda x: x.keys))
    series = [(next(k for k in path if k is not None),
               [(t, positions.get(k)) for t, k in zip(times, path, strict=True)])
              for path in ordered]
    pairs = compare_sky(times, series, candidates)
    forward = []
    for pair in pairs:
        later = [e for e in pair.residuals[initial:] if e is not None]
        forward.append(ForwardSupport(pair.track, pair.candidate, len(times)-initial,
                                      len(later), sum(e <= 2. for e in later)))
    return Followup(ordered, pairs, tuple(forward))
