"""Offline R08 six-epoch search. No ephemerides, image I/O or acceptance."""

from dataclasses import dataclass

from tools.scientific_transients.motion_forecast import _bounds, _grid, _near
from tools.scientific_transients.motion_quads import _integer


@dataclass(frozen=True)
class Track:
    keys: tuple[str, ...]
    denominator: int
    # (absolute midpoint, x numerator, y numerator) per future epoch
    predictions: tuple[tuple[int, int, int], ...]


def _fit(points, times, tolerance):
    # Exact least squares in each axis, times relative to the first exposure.
    t = times[:6]
    total = sum(t)
    squared = sum(x*x for x in t)
    den = 6*squared - total*total
    axes = []
    for axis in (1, 2):
        s = sum(p[axis] for p in points)
        st = sum(p[axis]*u for p, u in zip(points, t))
        axes.append((squared*s - total*st, 6*st - total*s))
    xy = tuple(tuple(a+b*u for a, b in axes) for u in times)
    for (_, x, y), (px, py) in zip(points, xy[:6]):
        if (x*den-px)**2 + (y*den-py)**2 > (den*tolerance)**2:
            return None
    return den, xy[6:]


def predict_six(frames, times, low=8_000_000, high=90_000_000,
                tolerance=2_000_000, *, budget=4_000_000, limit=100_000):
    """Fit six catalogs, then forecast at one to four additional times.

    Midpoints are integer microseconds. Rows are (unique key, x, y) in
    integer microarcseconds on the same local plane. All radii are inclusive.
    Ambiguous intermediate matches invalidate that endpoint hypothesis.
    Different output tracks may share detections.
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
    out = []
    for first in frames[0]:
        _, x, y = first
        for end in _near(grids[5], x, y, 1, high, spend, low):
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


def associate_six(tracks, epochs, radius=2_000_000, *, budget=4_000_000,
                  limit=100_000):
    """Match predictions to (midpoint, catalog) pairs without refitting.

    Return training keys -> tuple of sorted label tuples in epoch order.
    Empty tuples indicate no match within radius in a nonempty catalog.
    Matches are independent, so multiple tracks may share a future label.
    """
    spend = _bounds(budget, limit, radius)
    if type(tracks) is not tuple or len(tracks) > 100_000:
        raise ValueError("TRACKS")
    if type(epochs) not in (tuple, list) or not 1 <= len(epochs) <= 4:
        raise ValueError("EPOCHS")
    times = []
    for row in epochs:
        if (type(row) not in (tuple, list) or len(row) != 2 or not _integer(row[0])
                or (times and row[0] <= times[-1])):
            raise ValueError("EPOCH")
        times.append(row[0])

    seen = set()
    out = {}
    for track in tracks:
        if (type(track) is not Track or type(track.keys) is not tuple
                or len(track.keys) != 6
                or not all(type(k) is str and 1 <= len(k) <= 128 for k in track.keys)
                or len(set(track.keys)) != 6 or track.keys in out
                or type(track.denominator) is not int or track.denominator <= 0
                or track.denominator.bit_length() > 128
                or type(track.predictions) is not tuple
                or len(track.predictions) != len(times)):
            raise ValueError("TRACK")
        for t, prediction in zip(times, track.predictions):
            if (type(prediction) is not tuple or len(prediction) != 3
                    or not all(type(v) is int and v.bit_length() <= 192
                               for v in prediction)
                    or prediction[0] != t):
                raise ValueError("PREDICTION")
        seen.update(track.keys)
        out[track.keys] = ()

    for index, (_, frame) in enumerate(epochs):
        grid = _grid(frame, max(1, radius), seen)
        for track in tracks:
            _, x, y = track.predictions[index]
            labels = []
            for key, _, _ in _near(grid, x, y, track.denominator, radius, spend):
                if not limit:
                    raise ValueError("OUTPUT_NO_PARTIAL")
                limit -= 1
                labels.append(key)
            out[track.keys] += (tuple(sorted(labels)),)
    return out


def detector_motion(samples):
    """Squared pixel diameters for the first six detections and all supplied.

    Each chronological sample is (exposure ID, detector geometry ID, x, y).
    The caller must ensure common unregistered pixel coordinates and provide
    a single resolved path. The result never discards a candidate.
    """
    if type(samples) not in (tuple, list) or not 6 <= len(samples) <= 10:
        raise ValueError("SAMPLES")
    seen = set()
    points = []
    diameter = 0
    for sample in samples:
        if type(sample) not in (tuple, list) or len(sample) != 4:
            raise ValueError("SAMPLE")
        exposure, geometry, x, y = sample
        if not all(type(v) is str and 1 <= len(v) <= 128 and v.strip() == v
                   for v in (exposure, geometry)):
            raise ValueError("IDENTITY")
        if exposure in seen or geometry != samples[0][1]:
            raise ValueError("FRAME")
        if not all(type(v) is int and 0 <= v < 2**31 for v in (x, y)):
            raise ValueError("PIXEL")
        for u, v in points:
            diameter = max(diameter, (x-u)**2 + (y-v)**2)
        points.append((x, y))
        seen.add(exposure)
        if len(points) == 6:
            training = diameter
    return training, diameter
