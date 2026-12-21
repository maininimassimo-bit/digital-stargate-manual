"""Offline positional consistency across two observations and two references."""

from itertools import combinations

from .peak_pairs import _catalog, _distance, _number


def compare_references(rows, radius_arcsec):
    """Report all six pair counts and isolated four-way matches in input order.

    Required order: AX, AY, BX, BY (reference then observation). The caller
    validates provenance, chronology and sky registration. Ranks are one-based
    input indices. A match does not establish independence or source identity.
    """
    if not _number(radius_arcsec) or not 1e-6 <= radius_arcsec <= 3600:
        raise ValueError("RADIUS")
    if type(rows) is not list or len(rows) != 4:
        raise ValueError("LAYOUT")
    layout, catalogs = [], []
    for row in rows:
        if type(row) is not dict or set(row) != {"ref", "obs", "peaks"}:
            raise ValueError("LAYOUT")
        frame = (row["ref"], row["obs"])
        if any(type(n) is not int or not 0 < n < 2**53 for n in frame):
            raise ValueError("FRAME_IDS")
        layout.append(frame)
        catalogs.append(_catalog(row["peaks"]))
    a, x = layout[0]
    b, y = layout[3]
    if len({a, b, x, y}) != 4 or layout != [(a, x), (a, y), (b, x), (b, y)]:
        raise ValueError("LAYOUT")
    links = list(combinations(range(4), 2))
    sizes = list(map(len, catalogs))
    if sum(sizes[i] * sizes[j] for i, j in links) > 1_000_000:
        raise ValueError("COMPARISON_BUDGET")
    counts, matches = [], {}
    for i, j in links:
        right = [0] * sizes[j]
        candidates = {}
        edges = 0
        for p, left in enumerate(catalogs[i]):
            degree = 0
            for q, other in enumerate(catalogs[j]):
                distance = _distance(left, other)
                if distance <= radius_arcsec:
                    degree += 1
                    edges += 1
                    right[q] += 1
                    last = (q, distance)
            if degree == 1:
                candidates[p] = last
        unique = {p: v for p, v in candidates.items() if right[v[0]] == 1}
        matches[i, j] = unique
        counts.append({"catalogs": [i+1, j+1], "edges": edges, "isolated": len(unique)})
    groups = []
    for p in range(sizes[0]):
        if not all(p in matches[0, j] for j in (1, 2, 3)):
            continue
        indices = [p] + [matches[0, j][p][0] for j in (1, 2, 3)]
        distances = []
        for i, j in links:
            hit = matches[i, j].get(indices[i])
            if hit is None or hit[0] != indices[j]:
                break
            distances.append(hit[1])
        else:
            groups.append({"ranks": [v+1 for v in indices], "maxArcsec": max(distances)})
    return {"layout": [list(x) for x in layout], "sizes": sizes, "radiusArcsec": radius_arcsec,
            "comparisons": counts, "groups": groups, "scientificAcceptance": False,
            "externalSubmission": False}
