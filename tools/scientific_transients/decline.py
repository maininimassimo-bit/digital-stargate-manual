"""Offline two-band decline diagnostic for registered aperture flux maps."""


def rank_decline(g, r, controls):
    """Rank complete 9x9 maxima by the weaker band's direct decline score.

    Each aligned stack contains three references then early and late maps.
    Caller checks distinct exposures, chronology, PSF and registration.
    NaN masks a pixel across all ten maps. Supply distinct integer (x, y)
    control stars. At least nine must be finite and positive throughout.
    Keep positions where both median reference contrasts decline but stay
    positive. Direct scores may have either sign. Keep ties, descending
    score then y then x. Scores are descriptive, not probabilities.
    """
    import numpy as np

    for a in (g, r):
        if (type(a) is not np.ndarray or a.ndim != 3 or a.shape[0] != 5
                or min(a.shape[1:]) < 9 or a.shape != g.shape
                or a.dtype.kind != "f" or a.itemsize not in (4, 8)
                or np.isinf(a).any()):
            raise ValueError("expected two aligned five-map float stacks")
    h, w = g.shape[1:]
    common = np.isfinite(g).all(0) & np.isfinite(r).all(0)
    seen = set()
    stars = []
    for x, y in controls:
        if (type(x) is not int or type(y) is not int or not 0 <= x < w
                or not 0 <= y < h or (x, y) in seen):
            raise ValueError("invalid or duplicate control")
        seen.add((x, y))
        if common[y, x] and (g[:, y, x] > 0).all() and (r[:, y, x] > 0).all():
            stars.append((x, y))
    if len(stars) < 9:
        raise ValueError("insufficient usable controls")
    xs, ys = zip(*stars)

    def contrast(first, second):
        gain = np.median(second[ys, xs] / first[ys, xs])
        if not gain > 0:
            raise ValueError("invalid gain")
        diff = first[common] - second[common] / gain
        diff -= np.median(diff)
        scale = 1.4826 * np.median(abs(diff))
        if not scale > 0:
            raise ValueError("degenerate scale")
        result = np.full(common.shape, np.nan)
        result[common] = diff / scale
        return result

    eligible = common.copy()
    scores = []
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        for stack in (g, r):
            a = stack.astype(np.float64, copy=False)
            scores.append(contrast(a[3], a[4]))
            early, late = (np.median([contrast(frame, ref) for ref in a[:3]], axis=0)
                           for frame in a[3:])
            eligible &= (early > late) & (late > 0)
    score = np.minimum(*scores)
    windows = np.lib.stride_tricks.sliding_window_view(score, (9, 9))
    # A masked neighbor propagates NaN through max, excluding this center.
    peaks = np.zeros_like(common)
    peaks[4:-4, 4:-4] = score[4:-4, 4:-4] == windows.max(axis=(-2, -1))
    ranked = [(float(score[y, x]), int(y), int(x))
              for y, x in np.argwhere(peaks & eligible)]
    return dict(controls=stars, common=int(common.sum()), complete=int(peaks.sum()),
                ranking=sorted(ranked, reverse=True))
