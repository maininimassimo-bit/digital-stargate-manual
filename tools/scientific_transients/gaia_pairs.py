"""R08 reciprocal matching on complete local catalogs in arcseconds."""

from math import dist, floor

from .gaia_translation import _point, estimate


def _cell(point):
    return tuple(floor(x / 16) for x in point)


def _index(rows, stars):
    positions, cells = {}, {}
    for row in rows:
        if type(row) is not tuple or len(row) != 2:
            raise ValueError("ROW")
        key, point = row
        if stars:
            if (type(key) is not str or not 1 <= len(key) <= 19
                    or not key.isascii() or not key.isdecimal()
                    or key.startswith("0") or int(key) >= 2**63):
                raise ValueError("SOURCE")
        elif type(key) is not int or key < 0:
            raise ValueError("PEAK")
        if key in positions:
            raise ValueError("REUSE")
        positions[key] = _point(point)
        cells.setdefault(_cell(point), []).append(key)
    return positions, cells


def _single(point, index):
    # The only acceptable candidate must be alone within the closed
    # 8 arcsec disk and inside the open 2 arcsec disk.
    positions, cells = index
    x, y = _cell(point)
    found = None
    for i in range(x-1, x+2):
        for j in range(y-1, y+2):
            for key in cells.get((i, j), ()):
                separation = dist(point, positions[key])
                if separation <= 8:
                    if found is not None or separation >= 2:
                        return None
                    found = key
    return found


def pair_catalogs(detections, references):
    """Match (index, xy) to (Gaia source ID, propagated xy) before masking."""
    peaks = _index(detections, False)
    stars = _index(references, True)
    pairs = []
    for key in sorted(peaks[0]):
        point = peaks[0][key]
        source = _single(point, stars)
        if source is not None and _single(stars[0][source], peaks) == key:
            pairs.append((source, key, point, stars[0][source]))
    return tuple(pairs)


def estimate_field(detections, references, targets, fold=0):
    """Use all detections for ambiguity checks, then exclude the targets."""
    return estimate(pair_catalogs(detections, references), targets, fold)
