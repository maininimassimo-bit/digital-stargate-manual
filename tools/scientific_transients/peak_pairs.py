"""Offline positional diagnostics for two ordered peak catalogs sharing a reference."""

import math


def _number(value):
    return type(value) in (float, int) and abs(value) <= 1e100 and math.isfinite(value)


def _catalog(rows):
    if type(rows) is not list or len(rows) > 4096:
        raise ValueError("CATALOG")
    parsed = []
    for row in rows:
        if type(row) is not dict or set(row) != {"position", "score"}:
            raise ValueError("ROW")
        point = row["position"]
        score = row["score"]
        if type(point) is not list or len(point) != 2 or not all(map(_number, point)):
            raise ValueError("POSITION")
        ra, dec = point
        if not (0 <= ra < 360 and -90 <= dec <= 90):
            raise ValueError("POSITION")
        if not _number(score) or score <= 0:
            raise ValueError("SCORE")
        parsed.append((ra, dec, score))
    return parsed


def _distance(a, b):
    # Wrap the longitude difference before evaluating the haversine.
    delta = math.radians(math.remainder(a[0] - b[0], 360))
    lat = math.radians(a[1] - b[1])
    product = 0.0 if abs(a[1]) == 90 or abs(b[1]) == 90 else (
        math.cos(math.radians(a[1])) * math.cos(math.radians(b[1]))
    )
    h = math.sin(lat / 2)**2 + product * math.sin(delta / 2)**2
    return 7200 * math.degrees(math.asin(math.sqrt(min(1.0, h))))


def associate(reference, first, second, left, right, radius_arcsec):
    """Match positive peaks by reciprocal uniqueness, preserving one-based row numbers.

    Frame numbers and shared reference are caller declarations. Positions must be
    comparable sky coordinates in degrees. Scores must have comparable semantics.
    A pair is a diagnostic association only. No temporal or source identity is proven.
    """
    ids = (reference, first, second)
    if any(type(n) is not int or not 0 < n < 2**53 for n in ids) or len(set(ids)) != 3:
        raise ValueError("FRAME_IDS")
    if not _number(radius_arcsec) or not 0.000001 <= radius_arcsec <= 3600:
        raise ValueError("RADIUS")
    a, b = _catalog(left), _catalog(right)
    if len(a) * len(b) > 1_000_000:
        raise ValueError("PAIR_BUDGET")
    degree = [0] * len(b)
    unique = []
    edges = 0
    for i, p in enumerate(a):
        count = 0
        for j, q in enumerate(b):
            distance = _distance(p, q)
            if distance <= radius_arcsec:
                edges += 1
                count += 1
                degree[j] += 1
                last = (i, j, distance)
        if count == 1:
            unique.append(last)
    pairs = [
        {"ranks": [i+1, j+1], "separation": distance, "weakest": min(a[i][2], b[j][2])}
        for i, j, distance in unique if degree[j] == 1
    ]
    pairs.sort(key=lambda pair: (-pair["weakest"], pair["ranks"]))
    return {
        "reference": reference, "frames": [first, second],
        "counts": [len(a), len(b)], "radiusArcsec": radius_arcsec,
        "edges": edges, "isolated": pairs, "scientificAcceptance": False,
        "externalSubmission": False,
    }

