"""Descriptive recurrence in stored CFA coordinates. No automatic veto."""

from hashlib import sha256
from typing import NamedTuple


class Recurrence(NamedTuple):
    y: object
    x: object
    exposures: tuple
    positives: object
    persistent: object


def measure(mask, first, second):
    """Compare two filter groups of unregistered, full-frame uint16 LIGHTs.

    Each iterable yields (unique observation ID, 2-D NumPy array). The caller
    verifies sensor identity, orientation, binning, readout and filter metadata.
    Row order is the mask's row-major order after removing unsupported centers.
    Axis order for positives is group, horizontal offset (0,-64,+64), point.
    Persistent means strictly positive local contrast in at least 90 percent
    of each group. This exploratory threshold is not a defect classification.
    """
    import numpy as np

    if type(mask) is not np.ndarray or mask.ndim != 2 or mask.dtype != np.bool_:
        raise ValueError("expected a 2-D Boolean detector mask")
    h, w = mask.shape
    y, x = np.nonzero(mask)
    inside = (y >= 2) & (y < h-2) & (x >= 66) & (x < w-66)
    y, x = y[inside], x[inside]
    usable = ~(mask[y, x-64] | mask[y, x+64])
    y, x = y[usable], x[usable]
    if not len(y):
        raise ValueError("no centers with two unflagged controls")

    ids, digests = set(), set()
    counts = np.zeros((2, 3, len(y)), dtype=np.int64)
    totals = []
    for group, frames in enumerate((first, second)):
        n = 0
        for obs, frame in frames:
            if not isinstance(obs, str) or not obs.strip() or obs != obs.strip() or obs in ids:
                raise ValueError("invalid or duplicate observation ID")
            if (type(frame) is not np.ndarray or frame.shape != mask.shape
                    or frame.dtype.kind != 'u' or frame.dtype.itemsize != 2):
                raise ValueError("expected uint16 LIGHT matching mask geometry")
            digest = sha256(np.ascontiguousarray(frame, dtype='<u2')).digest()
            if digest in digests:
                raise ValueError("duplicate pixel array")
            ids.add(obs)
            digests.add(digest)
            for column, offset in enumerate((0, -64, 64)):
                u = x + offset
                # Preserve the parity of both detector axes for every sample.
                neighbors = [frame[y+dy, u+dx] for dy in (-2, 0, 2)
                             for dx in (-2, 0, 2) if dx or dy]
                counts[group, column] += frame[y, u] > np.median(neighbors, axis=0)
            n += 1
        if not n:
            raise ValueError("empty filter group")
        totals.append(n)
    limits = np.array([(9*n + 9)//10 for n in totals])
    flags = np.all(counts >= limits[:, None, None], axis=0)
    return Recurrence(y, x, tuple(totals), counts, flags)
