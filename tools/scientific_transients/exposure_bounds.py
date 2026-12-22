"""Offline consistency of exposure stamps with independent shutter witnesses."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Exposure:
    frame_sha256: str
    stamp: int
    stamp_error: int
    duration: int
    duration_error: int
    opened: tuple[int, int]
    closed: tuple[int, int]


def _tick(n):
    if type(n) is not int or abs(n) >= 2**63:
        raise ValueError("TICK")
    return n


def _interval(pair):
    if type(pair) is not tuple or len(pair) != 2 or _tick(pair[0]) > _tick(pair[1]):
        raise ValueError("INTERVAL")
    return pair


def _intersect(a, b):
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    return (lo, hi) if lo <= hi else None


def offset_ranges(rows, bounds, step):
    """Return feasible camera-minus-witness offsets, or None for inconsistency.

    All times are integer 100 ns ticks. Assume DATE-OBS describes opening.
    Offsets may change by at most step ticks per adjacent exposure.
    Inputs must already be independently linked, ordered and latency bounded.
    Feasibility does not establish accuracy, identity or provenance.
    """
    _interval(bounds)
    if _tick(step) < 0:
        raise ValueError("STEP")
    if type(rows) not in (list, tuple) or not 1 <= len(rows) <= 100_000:
        raise ValueError("ROWS")
    frames = set()
    windows = []
    previous_end = None
    for row in rows:
        if type(row) is not Exposure:
            raise ValueError("ROW")
        key = row.frame_sha256
        if (type(key) is not str or len(key) != 64 or key in frames
                or any(c not in "0123456789abcdef" for c in key)):
            raise ValueError("FRAME")
        frames.add(key)
        stamp, error = _tick(row.stamp), _tick(row.stamp_error)
        duration, uncertainty = _tick(row.duration), _tick(row.duration_error)
        if error < 0 or uncertainty < 0 or duration <= uncertainty:
            raise ValueError("UNCERTAINTY")
        start = _interval(row.opened)
        end = _interval(row.closed)
        if previous_end is not None and previous_end >= start[0]:
            raise ValueError("ORDER")
        previous_end = end[1]
        # Eliminate closing time using the allowed range of exposure lengths.
        feasible = _intersect(start, (end[0] - duration - uncertainty,
                                      end[1] - duration + uncertainty))
        windows.append(None if feasible is None else
                       (stamp - error - feasible[1], stamp + error - feasible[0]))

    # Validate all rows above even if an earlier exposure was inconsistent.
    result = []
    reach = bounds
    for window in windows:
        if window is None:
            return None
        current = _intersect(window, reach)
        if current is None:
            return None
        result.append(current)
        reach = (max(bounds[0], current[0] - step), min(bounds[1], current[1] + step))
    for i in range(len(result) - 2, -1, -1):
        lo, hi = result[i + 1]
        result[i] = _intersect(result[i], (lo - step, hi + step))
    return tuple(result)
