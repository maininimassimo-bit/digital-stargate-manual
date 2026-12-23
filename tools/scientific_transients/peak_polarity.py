"""Offline local polarity diagnostics on a common difference-image grid."""

from typing import NamedTuple

from .peak_pairs import _catalog, _distance, _number


class Support(NamedTuple):
    count: int
    nearest_rows: tuple
    distance_arcsec: float | None


class Evidence(NamedTuple):
    row: int
    positive: Support
    negative: Support


def _support(center, catalog, radius):
    nearest = None
    rows = []
    count = 0
    for index, peak in enumerate(catalog, 1):
        separation = _distance(center, peak)
        if separation > radius:
            continue
        count += 1
        if nearest is None or separation < nearest:
            rows = [index]
            nearest = separation
        elif separation == nearest:
            rows.append(index)
    return Support(count, tuple(rows), nearest)


def measure_polarity(reference, science, centers, positive, negative, radius_arcsec):
    """Report both signs separately without assigning or excluding candidates.

    Centers are eligible projections. Both catalogs must come from the same
    registered subtraction, with positive scores on D and -D respectively.
    The caller verifies these conditions. IDs and row numbers are provenance,
    not evidence of independence. No score comparison or matching is performed.
    """
    if any(type(n) is not int or not 0 < n < 2**53 for n in (reference, science)):
        raise ValueError("FRAME_IDS")
    if reference == science:
        raise ValueError("FRAME_IDS")
    if not _number(radius_arcsec) or not 0.000001 <= radius_arcsec <= 3600:
        raise ValueError("RADIUS")
    points, pos, neg = map(_catalog, (centers, positive, negative))
    if len(points) * (len(pos) + len(neg)) > 1_000_000:
        raise ValueError("PAIR_BUDGET")
    return tuple(
        Evidence(i, _support(p, pos, radius_arcsec), _support(p, neg, radius_arcsec))
        for i, p in enumerate(points, 1)
    )
