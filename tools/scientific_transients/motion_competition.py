"""Conditional single-night association diagnostics on an existing path."""
from dataclasses import dataclass
from typing import NamedTuple

from .motion_extension import _projection
from .motion_forecast import _grid
from .motion_quads import _integer


class _Fit(NamedTuple):
    epochs: tuple[int, ...]
    keys: tuple[str, ...]


@dataclass(frozen=True)
class Competition:
    time: int
    selected: str | None
    hits: tuple[str, ...]
    selected_squared: int | None
    nearest_other_squared: int | None
    denominator_squared: int


def inspect_path(frames, times, path):
    """Refit without each epoch and report every hit within two arcseconds.

    Use a common tangent plane in integer microarcseconds, strictly increasing
    integer times in a common unit, and globally unique keys as in link_night.
    Supply one key or None per frame, e.g. a path from Followup.detections
    with the corresponding projected catalogs. Missing epochs remain missing.
    Squared distances in microarcseconds squared are numerator / denominator_squared.
    Hits are sorted by key, never ranked. Input selection may already have used
    every exposure. This is neither independent validation nor identification.
    """
    if (any(type(x) not in (tuple, list) for x in (frames, times, path))
            or not 4 <= len(frames) <= 16 or len(times) != len(frames)
            or len(path) != len(frames)):
        raise ValueError('SPAN')
    if not all(map(_integer, times)) or any(a >= b for a, b in zip(times, times[1:])):
        raise ValueError('TIME')
    seen = set()
    xy = {}
    epochs = []
    for i, (frame, key) in enumerate(zip(frames, path)):
        if type(frame) not in (list, tuple) or len(frame) > 10_000:
            raise ValueError('ROWS')
        _grid(frame, 2_000_000, seen)
        if key is not None:
            if type(key) is not str or not 1 <= len(key) <= 128:
                raise ValueError('KEY')
            points = {k: (x, y) for k, x, y in frame}
            if key not in points:
                raise ValueError('WRONG_EPOCH')
            xy[key] = points[key]
            epochs.append(i)
    if len(epochs) < 4:
        raise ValueError('SUPPORT')

    output = []
    for i, frame in enumerate(frames):
        keep = tuple(j for j in epochs if j != i)
        fit = _Fit(keep, tuple(path[j] for j in keep))
        x, y, den = _projection(fit, xy, times, times[i])
        distances = {k: (u*den-x)**2 + (v*den-y)**2 for k, u, v in frame}
        hits = tuple(sorted(k for k, d in distances.items() if d <= (2_000_000*den)**2))
        chosen = distances.pop(path[i], None)
        output.append(Competition(times[i], path[i], hits, chosen,
                                  min(distances.values(), default=None), den**2))
    return tuple(output)
