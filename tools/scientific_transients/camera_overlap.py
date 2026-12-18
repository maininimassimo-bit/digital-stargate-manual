"""Cross-camera corroboration only. No rejection or identification."""
from math import asin, cos, degrees, dist, isfinite, radians, sin


def _vector(ra, dec):
    if any(type(x) not in (int, float) or not isfinite(x) for x in (ra, dec)):
        raise ValueError("COORDINATES")
    if not (0 <= ra < 360 and -90 <= dec <= 90):
        raise ValueError("DOMAIN")
    a, d = radians(ra), radians(dec)
    return cos(a)*cos(d), sin(a)*cos(d), sin(d)


def _prepare(track):
    if len(track) != 4:
        raise ValueError("COVERAGE")
    times = [row[0] for row in track]
    if any(type(t) is not int for t in times) or any(
            t >= u for t, u in zip(times, times[1:])):
        raise ValueError("TIME")
    xyz = [_vector(a, d) for t, a, d in track]
    if any(dist(xyz[0], v) > 0.01 for v in xyz):
        raise ValueError("LOCAL_ARC_REQUIRED")
    return times, xyz


def _position(data, t):
    times, xyz = data
    for i, (start, end) in enumerate(zip(times, times[1:])):
        if start <= t <= end:
            f = (t-start)/(end-start)
            p = [(1-f)*a+f*b for a, b in zip(xyz[i], xyz[i+1])]
            length = dist(p, (0, 0, 0))
            return tuple(v/length for v in p)
    raise ValueError("NO_EXTRAPOLATION")


def compare(first, second):
    """Compare two short, near-linear arcs on their common time interval.

    Each row contains an integer timestamp in microseconds on the same
    time scale and ICRS RA and Dec in degrees. The caller must establish
    independent cameras, clock alignment and negligible relative parallax.
    Results sample the union of observed epochs inside the overlap.
    """
    left, right = _prepare(first), _prepare(second)
    start = max(left[0][0], right[0][0])
    end = min(left[0][-1], right[0][-1])
    if start >= end:
        raise ValueError("NO_POSITIVE_OVERLAP")
    rows = []
    for t in sorted(set(left[0]+right[0])):
        if start <= t <= end:
            chord = dist(_position(left, t), _position(right, t))
            rows.append((t, degrees(2*asin(min(1., chord/2)))*3600))
    return rows

