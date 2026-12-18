"""Bounded offline search for linear motion in four tangent-plane catalogs."""

from collections import defaultdict


def _integer(value):
    return type(value) is int and abs(value) <= 10**16


def _index(frames, tolerance, high):
    seen = set()
    indices = []
    for epoch, frame in enumerate(frames):
        if type(frame) not in (tuple, list) or not 1 <= len(frame) <= 100_000:
            raise ValueError("COVERAGE")
        width = max(1, high if epoch == 3 else tolerance)
        grid = defaultdict(list)
        for row in frame:
            if type(row) not in (list, tuple) or len(row) != 3:
                raise ValueError("ROW")
            key, x, y = row
            if (type(key) is not str or not 1 <= len(key) <= 128 or key in seen
                    or not _integer(x) or not _integer(y)):
                raise ValueError("DETECTION")
            seen.add(key)
            if epoch:
                grid[x // width, y // width].append((key, x, y))
        indices.append((width, grid))
    return indices


def search(frames, times, low, high, tolerance, *, budget=4_000_000, limit=100_000):
    """Return all admissible tuples, including alternatives with shared detections.

    Each frame contains (unique label, x, y) rows. Times are integer microseconds.
    Positions and inclusive radial bounds use integer microarcseconds. The caller
    verifies provenance, epoch independence, timing and a common tangent plane.
    No track selection, classification, or authorization is implied.
    """
    if type(frames) not in (list, tuple) or len(frames) != 4:
        raise ValueError("FRAMES")
    if (type(times) not in (list, tuple) or len(times) != 4
            or not all(map(_integer, times))
            or any(t >= u for t, u in zip(times, times[1:]))):
        raise ValueError("TIMES")
    if (not all(_integer(v) and v >= 0 for v in (low, high, tolerance, budget, limit))
            or low > high or budget > 4_000_000 or limit > 100_000):
        raise ValueError("BOUNDS")
    indices = _index(frames, tolerance, high)
    used = 0

    def spend():
        nonlocal used
        used += 1
        if used > budget:
            raise ValueError("BUDGET_NO_PARTIAL")

    def nearby(epoch, x, y, denominator, radius):
        # The query position is rational. Keep its numerator until comparison.
        width, grid = indices[epoch]
        u = x // (denominator * width)
        v = y // (denominator * width)
        for a in range(u - 1, u + 2):
            for b in range(v - 1, v + 2):
                for key, px, py in grid.get((a, b), ()):
                    spend()
                    d2 = (x - px * denominator)**2 + (y - py * denominator)**2
                    if epoch == 3 and d2 < (low * denominator)**2:
                        continue
                    if d2 <= (radius * denominator)**2:
                        yield key, px, py

    span = times[3] - times[0]

    def interpolated(epoch, x, y, u, v):
        dt = times[epoch] - times[0]
        return nearby(epoch, (span-dt)*x + dt*u, (span-dt)*y + dt*v, span, tolerance)

    matches = []
    for start, x, y in frames[0]:
        for end, u, v in nearby(3, x, y, 1, high):
            first = [row[0] for row in interpolated(1, x, y, u, v)]
            if not first:
                continue
            for second, _, _ in interpolated(2, x, y, u, v):
                for key in first:
                    spend()
                    if len(matches) >= limit:
                        raise ValueError("OUTPUT_NO_PARTIAL")
                    matches.append((start, key, second, end))
    matches.sort()
    return dict(matches=matches, tested=used, counts=list(map(len, frames)),
                timesUs=list(times), minimumShiftUas=low, maximumShiftUas=high,
                toleranceUas=tolerance, scientificAcceptance=False, externalSubmission=False)

