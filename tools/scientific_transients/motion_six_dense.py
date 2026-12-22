"""Offline six-epoch search with an intermediate spatial index for dense fields."""

from tools.scientific_transients.motion_forecast import _bounds, _grid, _near
from tools.scientific_transients.motion_quads import _integer
from tools.scientific_transients.motion_six import Track, _fit


def predict_six_dense(frames, times, low=8_000_000, high=90_000_000,
                tolerance=2_000_000, *, budget=4_000_000, limit=100_000):
    """Fit six catalogs, then forecast at one to four additional times.

    Midpoints are integer microseconds. Rows are (unique key, x, y) in
    integer microarcseconds on the same local plane. All radii are inclusive.
    Ambiguous intermediate matches invalidate that endpoint hypothesis.
    Different output tracks may share detections.
    Budget counts grid rows examined. Exhaustion never returns partial results.
    """
    spend = _bounds(budget, limit, low, high, tolerance)
    if low > high:
        raise ValueError("RANGE")
    if type(frames) not in (tuple, list) or len(frames) != 6:
        raise ValueError("FRAMES")
    if (type(times) not in (tuple, list) or not 7 <= len(times) <= 10
            or not all(_integer(t) for t in times)
            or any(t >= u for t, u in zip(times, times[1:]))):
        raise ValueError("TIMES")
    rel = tuple(t-times[0] for t in times)
    span = rel[5]
    seen = set()
    grids = [_grid(f, max(1, high if i == 5 else tolerance), seen)
             for i, f in enumerate(frames)]
    early = rel[1]
    near_radius = (high*early + span - 1)//span + tolerance
    end_radius = (tolerance*span + early - 1)//early
    # Secondary indexes reuse the already validated rows. A possible second
    # point is at most high*early/span + tolerance from the first point.
    second_grid = _grid(frames[1], max(near_radius, 1), set())
    end_grid = _grid(frames[5], max(end_radius, 1), set())

    def endpoints(x, y):
        # Rearranging the second-point residual gives an endpoint disk
        # of radius tolerance*span/early. Round only outward for lookup.
        for _, u, v in _near(second_grid, x, y, 1, near_radius, spend):
            px = early*x + span*(u-x)
            py = early*y + span*(v-y)
            for end in _near(end_grid, px, py, early, end_radius, spend):
                distance = (end[1]-x)**2 + (end[2]-y)**2
                if not low**2 <= distance <= high**2:
                    continue
                # Discard fringe hits before verifying uniqueness. Otherwise
                # a second point just outside tolerance could duplicate a track.
                if ((end[1]*early-px)**2 + (end[2]*early-py)**2
                        <= (span*tolerance)**2):
                    yield end

    out = []
    for first in frames[0]:
        _, x, y = first
        for end in endpoints(x, y):
            points = [first]
            for i in range(1, 5):
                px = x*span + (end[1]-x)*rel[i]
                py = y*span + (end[2]-y)*rel[i]
                hits = _near(grids[i], px, py, span, tolerance, spend)
                one = next(hits, None)
                if one is None or next(hits, None) is not None:
                    break
                points.append(one)
            else:
                points.append(end)
                fit = _fit(points, rel, tolerance)
                if fit is None:
                    continue
                if len(out) >= limit:
                    raise ValueError("OUTPUT_NO_PARTIAL")
                den, positions = fit
                out.append(Track(tuple(p[0] for p in points), den,
                                 tuple((t, *xy) for t, xy in zip(times[6:], positions))))
    return tuple(sorted(out, key=lambda row: row.keys))
