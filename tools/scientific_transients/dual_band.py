"""Offline two-band persistence ranking on aligned aperture-flux cutouts."""


def _scores(np, stack, control):
    reference = stack[0] if control else np.median(stack[:3], axis=0)
    scores = []
    for frame in (stack[1:3] if control else stack[3:]):
        residual = frame - reference
        values = residual[np.isfinite(residual)]
        if not values.size:
            raise ValueError("empty reference overlap")
        center = np.median(values)
        scale = 1.4826 * np.median(abs(values - center))
        if not scale > 0:
            raise ValueError("degenerate residual scale")
        scores.append((residual - center) / scale)
    return scores


def _rank(np, score):
    valid = np.isfinite(score)
    seen = np.zeros_like(valid)
    peaks = []
    indices = np.flatnonzero(valid & (score >= 5))
    for k in indices[np.argsort(-score.ravel()[indices], kind="stable")]:
        y, x = map(int, divmod(int(k), score.shape[1]))
        if not seen[y, x]:
            peaks.append((x, y, float(score[y, x])))
            seen[max(0, y-5):y+6, max(0, x-5):x+6] = True
    return {"valid": int(valid.sum()), "peaks": peaks}


def rank_pair(g, r):
    """Each band contains three prior maps followed by two science maps.

    Caller checks dates, flux scale and registration. NaN marks unusable
    support. Control compares priors two and three against prior one.
    Keys are (negative, control, band). Peaks use zero-based cutout x,y
    and minimum signed robust score, with row-major tie breaking.
    Scores are empirical, not significance probabilities.
    """
    import numpy as np

    if any(type(a) is not np.ndarray for a in (g, r)):
        raise ValueError("use plain ndarrays with NaN for masked pixels")
    stacks = [g, r]
    shape = stacks[0].shape
    if len(shape) != 3 or shape[0] != 5 or not all(shape):
        raise ValueError("expected five nonempty maps per band")
    for a in stacks:
        if a.shape != shape or a.dtype.kind != "f" or a.dtype.itemsize not in (4, 8):
            raise ValueError("expected aligned float32 or float64 maps")
        if np.isinf(a).any():
            raise ValueError("infinite input")
    results = {}
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        for control in (False, True):
            first, second = [_scores(np, a.astype(np.float64, copy=False), control)
                             for a in stacks]
            for label, maps in (("g", first), ("r", second), ("joint", first + second)):
                for negative in (False, True):
                    score = -np.max(maps, axis=0) if negative else np.min(maps, axis=0)
                    results[negative, control, label] = _rank(np, score)
    return results
