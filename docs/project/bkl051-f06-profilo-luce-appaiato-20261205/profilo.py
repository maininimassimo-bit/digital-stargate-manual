"""Measure spatial illumination changes between matched raw flat/dark pairs."""


def profile(flat_first, flat_second, dark_first, dark_second, *, q_bounds, np):
    frames = flat_first, flat_second, dark_first, dark_second
    shape = flat_first.shape
    if len(shape) != 2 or any(s % 4 or s < 4 for s in shape):
        raise ValueError("F06_PROFILE_GEOMETRY")
    if any(f.shape != shape or f.dtype != flat_first.dtype or f.dtype.kind != "u" for f in frames):
        raise ValueError("F06_PROFILE_FRAME_MISMATCH")
    lower, upper = q_bounds
    if type(lower) not in (int, float) or type(upper) not in (int, float) or not (
        np.isfinite(lower) and np.isfinite(upper) and 0 < lower <= upper
    ):
        raise ValueError("F06_PROFILE_RATIO")
    first = flat_first.astype(np.float64) - dark_first
    second = flat_second.astype(np.float64) - dark_second
    totals = (float(first.sum()), float(second.sum()))
    if min(totals) <= 0:
        raise ValueError("F06_PROFILE_NONPOSITIVE_TOTAL")
    global_ratio = totals[0] / totals[1]
    h, w = (s // 4 for s in shape)
    tiles = []
    for row in range(4):
        for col in range(4):
            region = np.s_[row*h:(row+1)*h, col*w:(col+1)*w]
            subtotal = float(first[region].sum()), float(second[region].sum())
            if min(subtotal) <= 0:
                raise ValueError("F06_PROFILE_NONPOSITIVE_TILE")
            ratio = subtotal[0] / subtotal[1]
            tiles.append({
                "tile": [row, col], "ratio": ratio,
                "relativeToGlobal": ratio / global_ratio - 1,
                "relativeToMonitor": [ratio / upper - 1, ratio / lower - 1],
            })
    return {
        "shape": list(shape), "globalRatio": global_ratio,
        "globalRatioInsideMonitor": lower <= global_ratio <= upper,
        "maxAbsoluteRelativeToGlobal": max(abs(t["relativeToGlobal"]) for t in tiles),
        "tiles": tiles,
    }
