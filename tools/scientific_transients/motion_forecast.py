"""Bounded three-epoch motion forecasts and separate fourth-epoch association."""

from collections import defaultdict
from dataclasses import dataclass

from tools.scientific_transients.motion_quads import _integer


@dataclass(frozen=True)
class Forecast:
    keys: tuple[str, str, str]
    x: int
    y: int
    denominator: int


def _bounds(budget, limit, *values):
    if (not all(_integer(v) and v >= 0 for v in (budget, limit, *values))
            or budget > 4_000_000 or limit > 100_000):
        raise ValueError("BOUNDS")

    def spend():
        nonlocal budget
        budget -= 1
        if budget < 0:
            raise ValueError("BUDGET_NO_PARTIAL")
    return spend


def _grid(frame, width, seen):
    if type(frame) not in (tuple, list) or not 1 <= len(frame) <= 100_000:
        raise ValueError("COVERAGE")
    cells = defaultdict(list)
    for row in frame:
        if type(row) not in (tuple, list) or len(row) != 3:
            raise ValueError("ROW")
        key, x, y = row
        if (type(key) is not str or not 1 <= len(key) <= 128 or key in seen
                or not _integer(x) or not _integer(y)):
            raise ValueError("DETECTION")
        seen.add(key)
        cells[x // width, y // width].append((key, x, y))
    return cells


def _near(cells, x, y, den, radius, spend, low=0):
    width = max(radius, 1)
    i, j = x // (den * width), y // (den * width)
    for u in range(i - 1, i + 2):
        for v in range(j - 1, j + 2):
            for key, a, b in cells.get((u, v), ()):
                spend()
                distance = (x - a * den)**2 + (y - b * den)**2
                if (low * den)**2 <= distance <= (radius * den)**2:
                    yield key, a, b


def predict(frames, times, low, high, tolerance, *, budget=4_000_000, limit=100_000):
    """Fit three catalogs and predict at times[3] before seeing the fourth.

    Times in integer microseconds. Coordinates and inclusive radial bounds in
    integer microarcseconds on one tangent plane. The shift bounds apply from
    first to third. Tolerance applies to the second point vs interpolation.
    """
    if type(frames) not in (list, tuple) or len(frames) != 3:
        raise ValueError("FRAMES")
    if (type(times) not in (list, tuple) or len(times) != 4
            or not all(map(_integer, times))
            or any(t >= u for t, u in zip(times, times[1:]))):
        raise ValueError("TIMES")
    spend = _bounds(budget, limit, low, high, tolerance)
    if low > high:
        raise ValueError("BOUNDS")
    seen = set()
    _grid(frames[0], 1, seen)
    middle = _grid(frames[1], max(1, tolerance), seen)
    last = _grid(frames[2], max(1, high), seen)
    _, dt, span, target = [t - times[0] for t in times]
    # Exact unweighted least-squares prediction weights for the three epochs.
    ts = (0, dt, span)
    total = sum(ts)
    squares = sum(t*t for t in ts)
    den = 3*squares - total**2
    a, b, c = [squares - total*target + (3*target-total)*t for t in ts]
    out = []
    for first, x, y in frames[0]:
        for end, u, v in _near(last, x, y, 1, high, spend, low):
            px, py = (span-dt)*x + dt*u, (span-dt)*y + dt*v
            for mid, mx, my in _near(middle, px, py, span, tolerance, spend):
                if len(out) >= limit:
                    raise ValueError("OUTPUT_NO_PARTIAL")
                out.append(Forecast((first, mid, end), a*x+b*mx+c*u, a*y+b*my+c*v, den))
    return tuple(sorted(out, key=lambda row: row.keys))


def associate(forecasts, fourth, radius, *, budget=4_000_000, limit=100_000):
    """Return all fourth-epoch labels per predicted triplet, including empty tuples.

    Accepts the in-memory output of predict. Caller verifies catalog provenance,
    time, units and frame independence. No selection or scientific acceptance.
    """
    spend = _bounds(budget, limit, radius)
    if type(forecasts) is not tuple or len(forecasts) > 100_000:
        raise ValueError("FORECASTS")
    seen = set()
    out = {}
    for f in forecasts:
        if (type(f) is not Forecast or type(f.keys) is not tuple or len(f.keys) != 3
                or not all(type(k) is str and 1 <= len(k) <= 128 for k in f.keys)
                or len(set(f.keys)) != 3 or f.keys in out
                or not all(type(v) is int and v.bit_length() <= 192
                           for v in (f.x, f.y, f.denominator)) or f.denominator <= 0):
            raise ValueError("FORECAST")
        seen.update(f.keys)
        out[f.keys] = ()
    cells = _grid(fourth, max(1, radius), seen)
    for f in forecasts:
        labels = []
        for key, _, _ in _near(cells, f.x, f.y, f.denominator, radius, spend):
            if limit == 0:
                raise ValueError("OUTPUT_NO_PARTIAL")
            limit -= 1
            labels.append(key)
        out[f.keys] = tuple(sorted(labels))
    return out

