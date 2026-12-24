"""Three-catalog offline diagnostic. Retain every detection, including ambiguity."""
from itertools import combinations

from tools.scientific_transients.peak_pairs import _catalog, _distance, _number


def components(reference, frames, catalogs, radius_arcsec):
    """Return complete cross-frame groups and explicitly unresolved components."""
    if type(frames) is not list or len(frames) != 3:
        raise ValueError("FRAME_IDS")
    identifiers = [reference] + frames
    if (any(type(i) is not int or not 0 < i < 2**53 for i in identifiers)
            or len(set(identifiers)) != 4):
        raise ValueError("FRAME_IDS")
    if type(catalogs) is not list or len(catalogs) != 3:
        raise ValueError("CATALOGS")
    if not _number(radius_arcsec) or not 1e-6 <= radius_arcsec <= 3600:
        raise ValueError("RADIUS")
    tables = [_catalog(rows) for rows in catalogs]
    if sum(len(a)*len(b) for a, b in combinations(tables, 2)) > 1_000_000:
        raise ValueError("PAIR_BUDGET")

    # Union by size avoids storing the full graph in a crowded field.
    parent = {}
    size = {}
    degree = {}
    for epoch, rows in enumerate(tables):
        for rank in range(1, len(rows)+1):
            node = (epoch, rank)
            parent[node] = node
            size[node] = 1
            degree[node] = 0

    def root(node):
        while parent[node] != node:
            node = parent[node]
        return node

    for a, b in combinations(range(3), 2):
        for i, p in enumerate(tables[a], 1):
            for j, q in enumerate(tables[b], 1):
                if _distance(p, q) > radius_arcsec:
                    continue
                degree[a, i] += 1
                degree[b, j] += 1
                left, right = root((a, i)), root((b, j))
                if left != right:
                    if size[left] < size[right]:
                        left, right = right, left
                    parent[right] = left
                    size[left] += size[right]

    groups = {}
    for node in parent:
        groups.setdefault(root(node), []).append(node)
    result = []
    for group in groups.values():
        edges = sum(degree[node] for node in group)//2
        n = len(group)
        if n == 1:
            status = "single"
        elif len({epoch for epoch, _ in group}) != n or 2*edges != n*(n-1):
            status = "ambiguous"
        else:
            status = "pair" if n == 2 else "triple"
        result.append({"status": status, "edges": edges,
                       "members": [[frames[e], i] for e, i in group]})
    return {"reference": reference, "frames": frames.copy(), "radiusArcsec": radius_arcsec,
            "components": result, "scientificAcceptance": False, "externalSubmission": False}
