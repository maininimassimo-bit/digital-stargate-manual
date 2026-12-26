"""Offline ordinal diagnostics for six chronological difference catalogs."""
from itertools import combinations, permutations
from math import cos, dist, radians, sin

from tools.scientific_transients.peak_pairs import _number


def _vector(peak):
    if (type(peak) is not dict or set(peak) != {"position", "sign"}
            or type(peak["sign"]) is not int or peak["sign"] not in (-1, 1)):
        raise ValueError("PEAK")
    pos = peak["position"]
    if (type(pos) is not list or len(pos) != 2 or not all(map(_number, pos))
            or not 0 <= pos[0] < 360 or not -90 <= pos[1] <= 90):
        raise ValueError("POSITION")
    ra, dec = map(radians, pos)
    return cos(dec)*cos(ra), cos(dec)*sin(ra), sin(dec)


def epoch_orders(frames, catalogs, radius_arcsec):
    """Caller supplies four distinct IDs in time order and later-minus-earlier signs.

    Positions are degrees in a common celestial frame. Orders run faint to bright.
    This checks ordinal compatibility only. Neither ordering nor sign consistency
    establishes astrophysical origin or independence of the detections.
    """
    if (type(frames) is not list or len(frames) != 4
            or any(type(i) is not int or not 0 < i < 2**53 for i in frames)
            or len(set(frames)) != 4):
        raise ValueError("FRAMES")
    if not _number(radius_arcsec) or not 1e-4 <= radius_arcsec <= 3600:
        raise ValueError("RADIUS")
    if type(catalogs) is not list or len(catalogs) != 6:
        raise ValueError("CATALOGS")
    pairs = list(combinations(frames, 2))
    points = {}
    signs = {}
    for pair, row in zip(pairs, catalogs):
        if (type(row) is not dict or set(row) != {"earlier", "later", "peaks"}
                or type(row["earlier"]) is not int or type(row["later"]) is not int
                or (row["earlier"], row["later"]) != pair):
            raise ValueError("PAIR")
        peaks = row["peaks"]
        if type(peaks) is not list or len(peaks) + len(points) > 1400:
            raise ValueError("PEAKS")
        for index, peak in enumerate(peaks, 1):
            node = (*pair, index)
            points[node] = _vector(peak)
            signs[node] = peak["sign"]

    # Include same-catalog neighbours to flag blends even if only one
    # member has a direct match in a second exposure pair.
    parent = {node: node for node in points}
    degree = dict.fromkeys(points, 0)

    def root(node):
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    limit = 2*sin(radians(radius_arcsec/3600)/2)
    for left, right in combinations(points, 2):
        if dist(points[left], points[right]) <= limit:
            degree[left] += 1
            degree[right] += 1
            parent[root(left)] = root(right)
    groups = {}
    for node in points:
        groups.setdefault(root(node), []).append(node)

    components = []
    for group in groups.values():
        seen = {node[:2] for node in group}
        covers = sum(not set(a).intersection(b) for a, b in combinations(seen, 2))
        ambiguous = len(seen) != len(group) or any(
            degree[node] != len(group)-1 for node in group)
        orders = []
        if not ambiguous:
            for order in permutations(frames):
                if all((order.index(b)-order.index(a))*signs[a, b, i] > 0
                       for a, b, i in group):
                    orders.append(list(order))
        status = "ambiguous" if ambiguous else "compatible" if orders else "contradiction"
        components.append(dict(status=status, orders=orders, disjointPairings=covers,
                               repeated=bool(orders) and covers >= 2,
                               members=[list(node) for node in group]))
    return dict(components=components, frames=frames.copy(), radiusArcsec=radius_arcsec,
                scientificAcceptance=False, externalSubmission=False)
