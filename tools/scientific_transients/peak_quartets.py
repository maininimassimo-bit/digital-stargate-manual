"""Offline associations of signed difference peaks on a common pixel grid."""
from itertools import combinations, product
from math import dist

from tools.scientific_transients.peak_pairs import _number


def quartets(references, observations, catalogs, radius_pixels):
    """Match two references crossed with two observations. Keep unresolved peaks."""
    if any(type(x) is not list or len(x) != 2 for x in (references, observations)):
        raise ValueError("FRAME_IDS")
    frames = references + observations
    if (any(type(i) is not int or not 0 < i < 2**53 for i in frames)
            or len(set(frames)) != 4):
        raise ValueError("FRAME_IDS")
    if not _number(radius_pixels) or not 1e-6 <= radius_pixels <= 4096:
        raise ValueError("RADIUS")
    pairs = list(product(references, observations))
    if type(catalogs) is not list or len(catalogs) != 4:
        raise ValueError("CATALOGS")
    tables = []
    for row, (ref, obs) in zip(catalogs, pairs):
        if (type(row) is not dict or set(row) != {"earlier", "later", "peaks"}
                or type(row["earlier"]) is not int or type(row["later"]) is not int
                or (row["earlier"], row["later"]) != (ref, obs)):
            raise ValueError("PAIR")
        peaks = row["peaks"]
        if type(peaks) is not list or len(peaks) > 4096:
            raise ValueError("PEAKS")
        table = []
        for p in peaks:
            if type(p) is not dict or set(p) != {"xy", "score", "sign"}:
                raise ValueError("PEAK")
            xy = p["xy"]
            if (type(xy) is not list or len(xy) != 2
                    or not all(_number(v) and abs(v) <= 1e7 for v in xy)):
                raise ValueError("POSITION")
            if type(p["sign"]) is not int or p["sign"] not in (-1, 1):
                raise ValueError("SIGN")
            if not _number(p["score"]) or p["score"] <= 0:
                raise ValueError("SCORE")
            table.append((p["sign"], tuple(xy)))
        tables.append(table)
    comparisons = list(combinations(range(4), 2))
    if sum(len(tables[i])*len(tables[j]) for i, j in comparisons) > 1_000_000:
        raise ValueError("PAIR_BUDGET")

    # Retain row numbers in the original mixed-sign input, starting at one.
    parent = {(i, j): (i, j) for i, table in enumerate(tables)
              for j in range(len(table))}
    degree = dict.fromkeys(parent, 0)
    size = dict.fromkeys(parent, 1)

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in comparisons:
        for i, (sign, p) in enumerate(tables[a]):
            for j, (other, q) in enumerate(tables[b]):
                if sign != other or dist(p, q) > radius_pixels:
                    continue
                degree[a, i] += 1
                degree[b, j] += 1
                x, y = root((a, i)), root((b, j))
                if x != y:
                    if size[x] < size[y]:
                        x, y = y, x
                    parent[y] = x
                    size[x] += size[y]

    groups = {}
    for node in parent:
        groups.setdefault(root(node), []).append(node)
    result = []
    for members in groups.values():
        edges = sum(degree[node] for node in members)//2
        n = len(members)
        status = "ambiguous"
        if len({a for a, _ in members}) == n and 2*edges == n*(n-1):
            status = ("single", "pair", "triple", "quartet")[n-1]
        a, i = members[0]
        result.append({"status": status, "sign": tables[a][i][0], "edges": edges,
                       "members": [[*pairs[k], j+1] for k, j in members]})
    return {"components": result, "radiusPixels": radius_pixels,
            "references": references.copy(), "observations": observations.copy(),
            "scientificAcceptance": False, "externalSubmission": False}
