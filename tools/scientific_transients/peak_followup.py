"""Lossless offline follow-up of two ordered residual peak lists.

The caller supplies comparable WCS positions, common reference and frame order.
An isolated association is not confirmation of a transient. Absence of a match
does not establish coverage. Flags annotate a peak and never suppress it.
"""
from .peak_pairs import _catalog, _distance, associate


def _split(rows):
    if type(rows) is not list or len(rows) > 4096:
        raise ValueError("CATALOG")
    catalog, flags = [], []
    for row in rows:
        if type(row) is not dict or set(row) != {"position", "score", "temporalFlag"}:
            raise ValueError("ANNOTATED_PEAK")
        flag = row["temporalFlag"]
        if flag is not None and type(flag) is not bool:
            raise ValueError("TEMPORAL_FLAG")
        flags.append(flag)
        catalog.append({"position": row["position"], "score": row["score"]})
    return catalog, flags


def follow_up(reference, first, second, left, right, radius_arcsec):
    """Return all peaks in input order, including unmatched and ambiguous ones.

    temporalFlag is True for a suspect peak, False for a negative screen and
    None for unavailable evidence. The two catalogs may both be empty.
    """
    a, af = _split(left)
    b, bf = _split(right)
    pairs = associate(reference, first, second, a, b, radius_arcsec)
    catalogs = (_catalog(a), _catalog(b))
    # Count both sides of non-isolated edges without materializing the graph.
    degrees = [[0] * len(c) for c in catalogs]
    for i, p in enumerate(catalogs[0]):
        for j, q in enumerate(catalogs[1]):
            if _distance(p, q) <= radius_arcsec:
                degrees[0][i] += 1
                degrees[1][j] += 1
    partners = [{}, {}]
    for pair in pairs["isolated"]:
        i, j = pair["ranks"]
        partners[0][i], partners[1][j] = j, i
    retained = []
    for side, frame in enumerate((first, second)):
        flags = (af, bf)[side]
        for rank, (ra, dec, score) in enumerate(catalogs[side], 1):
            count = degrees[side][rank - 1]
            partner = partners[side].get(rank)
            status = "ISOLATED_PAIR" if partner is not None else (
                "AMBIGUOUS" if count else "UNMATCHED"
            )
            retained.append({
                "frame": frame, "rank": rank, "position": [ra, dec],
                "score": score, "temporalFlag": flags[rank - 1],
                "status": status, "neighbors": count, "otherRank": partner,
            })
    return {
        "association": pairs, "retained": retained,
        "automaticRejection": False, "scientificAcceptance": False,
        "externalSubmission": False,
    }
