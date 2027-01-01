"""Offline two-epoch exposure reuse diagnostics for one candidate and band."""


def disjoint_pairs(pairs, *, excluded=()):
    """Return a deterministic maximum matching after excluding discovery IDs.

    Use canonical positive integer exposure IDs from a single survey, not
    filenames or detector IDs. Each exposure must belong to just one epoch.
    Call separately for each band and each selection rule. No independence
    beyond distinct exposure IDs is implied.
    """
    if type(pairs) not in (list, tuple) or type(excluded) not in (list, tuple):
        raise ValueError("expected sequences")
    if any(type(x) is not int or x <= 0 for x in excluded):
        raise ValueError("invalid exclusion")
    banned = set(excluded)
    graph = {}
    right = set()
    for pair in pairs:
        if type(pair) not in (list, tuple) or len(pair) != 2 or any(
                type(x) is not int or x <= 0 for x in pair):
            raise ValueError("invalid exposure pair")
        a, b = pair
        graph.setdefault(a, set()).add(b)
        right.add(b)
    if right.intersection(graph):
        raise ValueError("overlapping epochs")

    # Breadth-first augmenting paths. Each visited right vertex remembers
    # its predecessor so reassignment does not depend on recursion depth.
    edges = {a: sorted(bs - banned) for a, bs in graph.items() if a not in banned}
    owner = {}
    chosen = {}
    for start in sorted(edges):
        queue = [start]
        previous = {}
        for left in queue:
            for b in edges[left]:
                if b in previous:
                    continue
                previous[b] = left
                if b in owner:
                    queue.append(owner[b])
                    continue
                while True:
                    a = previous[b]
                    old = chosen.get(a)
                    chosen[a] = b
                    owner[b] = a
                    if old is None:
                        break
                    b = old
                break
            else:
                continue
            break
    return tuple(sorted(chosen.items()))
