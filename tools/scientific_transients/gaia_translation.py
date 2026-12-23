"""R08 per-exposure tangent-plane translation diagnostic. No WCS writes."""

from dataclasses import dataclass
from hashlib import sha256
from math import dist, isfinite
from statistics import median


@dataclass(frozen=True)
class Translation:
    training: int
    check: int
    before: float
    after: float
    subtract_arcsec: tuple | None


def _point(p):
    if (type(p) is not tuple or len(p) != 2 or
            any(type(x) not in (int, float) or not -3600 <= x <= 3600
                or not isfinite(x) for x in p)):
        raise ValueError("TANGENT_ARCSEC")
    return p


def estimate(matches, targets, fold=0):
    """Measure observed minus catalog offset on pre-matched Gaia DR3 stars.

    Each row is (source_id as decimal str, detection index, measured xy,
    propagated reference xy). Pairs must already be isolated and reciprocal.
    Supply four target positions: two forecasts, peak and difference centroid.
    All coordinates share a local frame, in arcseconds. Never choose a fold
    on the basis of its score. None means no supported translation.
    """
    if type(fold) is not int or not 0 <= fold < 4:
        raise ValueError("FOLD")
    if type(targets) is not tuple or len(targets) != 4:
        raise ValueError("TARGETS")
    centers = tuple(map(_point, targets))
    train, check = [], []
    sources, peaks = set(), set()
    for row in matches:
        if type(row) is not tuple or len(row) != 4:
            raise ValueError("MATCH")
        source, peak, observed, reference = row
        if (type(source) is not str or not 1 <= len(source) <= 19
                or not source.isascii() or not source.isdecimal()
                or source.startswith("0") or int(source) >= 2**63
                or type(peak) is not int or peak < 0):
            raise ValueError("IDENTITY")
        if source in sources or peak in peaks:
            raise ValueError("REUSE")
        sources.add(source)
        peaks.add(peak)
        if dist(_point(observed), _point(reference)) >= 2:
            raise ValueError("RADIUS")
        if any(dist(observed, t) <= 15 for t in centers):
            continue
        bucket = sha256(source.encode("ascii")).digest()[0] // 64
        sample = check if bucket == fold else train
        sample.append(tuple(x-y for x, y in zip(observed, reference)))
    if len(train) < 20 or len(check) < 5:
        raise ValueError("SUPPORT")
    offset = tuple(map(median, zip(*train)))
    before = median(dist(p, (0, 0)) for p in check)
    after = median(dist(p, offset) for p in check)
    return Translation(len(train), len(check), before, after,
                       offset if after < before else None)
