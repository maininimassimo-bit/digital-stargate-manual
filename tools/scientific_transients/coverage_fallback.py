"""Offline supplemental search on missing science pixels only."""
from .dual_band import _scores, rank_pair


def supplement(g, r, extra_g, extra_r):
    """Return original rankings and supplemental joint detections by sign.

    Each extra array holds two registered science maps in epoch order.
    Caller verifies identities, same nights, filters, scale and WCS.
    Source flags in g1,g2,r1,r2 order are true for substitute exposures.
    No alternative is used for valid primary scores or reference frames.
    Review entries retain supplemental peaks whose closed 3-pixel
    association disks touch a primary or higher-ranked accepted peak.
    These are ambiguous, not additional independent detections.
    """
    import numpy as np

    original = rank_pair(g, r)
    scores, replacements = [], []
    with np.errstate(over="raise", divide="raise", invalid="raise"):
        for primary, other in ((g, extra_g), (r, extra_r)):
            if (type(other) is not np.ndarray or other.shape != primary[3:].shape
                    or other.dtype.kind != "f" or other.dtype.itemsize not in (4, 8)
                    or np.isinf(other).any()):
                raise ValueError("expected two aligned floating maps per band")
            stack = primary.astype(np.float64, copy=False)
            alternate = np.concatenate((stack[:3], other))
            first = _scores(np, stack, False)
            second = _scores(np, alternate, False)
            for x, y in zip(first, second):
                missing = ~np.isfinite(x)
                scores.append(np.where(missing, y, x))
                replacements.append(missing)

    new = np.any(replacements, axis=0)
    supplemental = {}
    for negative in (False, True):
        score = -np.max(scores, axis=0) if negative else np.min(scores, axis=0)
        score[~new] = np.nan
        valid = int(np.isfinite(score).sum())
        for x, y, _ in original[negative, False, "joint"]["peaks"]:
            score[max(0, y-5):y+6, max(0, x-5):x+6] = np.nan
        searchable = int(np.isfinite(score).sum())
        # Accepted peaks and the primary mask exclude the inner 5-pixel square.
        # On the integer grid only four offsets can still touch at 6.
        occupied = {(x, y) for x, y, _ in original[negative, False, "joint"]["peaks"]}
        peaks, review = [], []
        indices = np.flatnonzero(score >= 5)
        for index in indices[np.argsort(-score.ravel()[indices], kind="stable")]:
            y, x = map(int, divmod(index, score.shape[1]))
            if not np.isfinite(score[y, x]):
                continue
            record = (x, y, float(score[y, x]), tuple(bool(m[y, x]) for m in replacements))
            neighbors = tuple(p for p in ((x-6, y), (x+6, y), (x, y-6), (x, y+6))
                              if p in occupied)
            if neighbors:
                review.append((record, neighbors))
            else:
                peaks.append(record)
                occupied.add((x, y))
                score[max(0, y-5):y+6, max(0, x-5):x+6] = np.nan
        supplemental[negative] = {
            "additional_valid": valid,
            "searchable": searchable,
            "peaks": peaks,
            "review": review,
        }
    return original, supplemental
