"""Evaluate already selected triples at a withheld time on the same TAN plane."""

from tools.scientific_transients.motion_forecast import Forecast, _grid, _integer


def project_selected(frames, times, triples, target):
    """Return exact Forecast values, with no access to the withheld catalog.

    Frame rows are (key, x, y) as in motion_forecast.predict. The caller must
    preserve the original selection, verify units, provenance and timestamps,
    and keep the held-out image separate. Supports interpolation and forward
    extrapolation. No ranking or automatic artifact rejection.
    """
    if type(frames) not in (tuple, list) or len(frames) != 3:
        raise ValueError("FRAMES")
    if (type(times) not in (tuple, list) or len(times) != 3
            or not all(map(_integer, times)) or not times[0] < times[1] < times[2]
            or not _integer(target) or target <= times[0] or target in times):
        raise ValueError("TIMES")
    if type(triples) not in (tuple, list) or len(triples) > 100_000:
        raise ValueError("TRIPLES")
    seen = set()
    catalogs = []
    for frame in frames:
        _grid(frame, 1, seen)
        catalogs.append({k: (x, y) for k, x, y in frame})

    ts = [t - times[0] for t in times]
    u = target - times[0]
    total = sum(ts)
    squares = sum(t*t for t in ts)
    den = 3*squares - total**2
    weights = [squares - total*u + (3*u - total)*t for t in ts]
    results = {}
    for keys in triples:
        if (type(keys) is not tuple or len(keys) != 3
                or not all(type(k) is str and 1 <= len(k) <= 128 and k in c
                           for k, c in zip(keys, catalogs))
                or keys in results):
            raise ValueError("TRIPLE")
        rows = [c[k] for k, c in zip(keys, catalogs)]
        x, y = (sum(w * val for w, val in zip(weights, col)) for col in zip(*rows))
        results[keys] = Forecast(keys, x, y, den)
    return tuple(results[k] for k in sorted(results))
