"""Spatial consistency of disjoint exposure pairs on a registered pixel grid."""

from .exposure_pairs import disjoint_pairs


def coherent_peaks(peaks, *, excluded=()):
    """Return a largest set of disjoint peaks within one pixel of each other.

    Each row is (early exposure ID, late exposure ID, integer x, integer y).
    Supply a single survey, band, candidate, sign and common pixel grid,
    with search-radius and quality cuts already applied. Coordinates may
    be signed offsets. No rounding, significance or acceptance is implied.
    """
    if type(peaks) not in (list, tuple) or type(excluded) not in (list, tuple):
        raise ValueError("expected sequences")
    if any(type(n) is not int or n <= 0 for n in excluded):
        raise ValueError("invalid exclusion")
    banned = set(excluded)
    early, late = set(), set()
    groups = {}
    for row in peaks:
        if type(row) not in (list, tuple) or len(row) != 4 or any(
                type(n) is not int for n in row):
            raise ValueError("invalid peak")
        a, b, x, y = row
        if a <= 0 or b <= 0:
            raise ValueError("invalid exposure")
        early.add(a)
        late.add(b)
        if a in banned or b in banned:
            continue
        # A unit-diameter set on the integer lattice fits on one horizontal
        # or vertical unit segment. Index each point by all incident segments.
        for segment in ((x, y, 0), (x - 1, y, 0), (x, y, 1), (x, y - 1, 1)):
            edges = groups.setdefault(segment, {})
            edges[a, b] = min((x, y), edges.get((a, b), (x, y)))
    if early & late:
        raise ValueError("overlapping epochs")

    best = ()
    for edges in groups.values():
        if len(edges) < len(best):
            continue
        matched = disjoint_pairs(list(edges))
        result = tuple((*pair, *edges[pair]) for pair in matched)
        if len(result) > len(best) or (len(result) == len(best) and result < best):
            best = result
    return best
