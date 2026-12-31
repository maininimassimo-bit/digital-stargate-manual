"""Offline diagnostic only. Never remove a peak or issue a classification."""


def _measure(np, science, reference, sky):
    if not (np.isfinite(science).all() and np.isfinite(reference).all()):
        return None, None
    diff = science - reference
    level = np.median(diff[sky])
    noise = 1.4826 * np.median(abs(diff[sky] - level))
    diff -= level
    j, i = np.unravel_index(np.argmax(diff[5:14, 5:14]), (9, 9))
    j += 5
    i += 5
    peak = diff[j, i]
    total = diff[j-2:j+3, i-2:i+3].sum()
    if noise <= 0 or peak <= 10 * noise or total <= 0:
        return None, None
    neighbor = max(diff[j-1, i], diff[j+1, i], diff[j, i-1], diff[j, i+1])
    contrast = (reference[5:14, 5:14].max() - np.median(reference[sky])) / peak
    return bool(peak + neighbor > 0.75 * total), float(contrast)


def assess(science, reference, invalid):
    """Four aligned science/reference stamp pairs in g1,g2,r1,r2 order.

    The caller verifies exposure identities and supplies the union mask.
    Return advisory label, concentration votes and reference-to-peak ratios.
    """
    import numpy as np

    if any(type(a) is not np.ndarray or a.shape != (4, 19, 19)
           for a in (science, reference, invalid)):
        raise ValueError("expected four 19 by 19 stamps per input")
    if invalid.dtype.kind != "b" or any(
        a.dtype.kind != "f" or a.dtype.itemsize not in (4, 8)
        for a in (science, reference)
    ):
        raise ValueError("expected floating data and boolean exclusions")
    sky = np.hypot(*np.mgrid[-9:10, -9:10]) >= 7
    results = []
    with np.errstate(over="raise", invalid="raise", divide="raise", under="raise"):
        for a, b, mask in zip(science, reference, invalid):
            vote = (None, None)
            if not mask.any():
                try:
                    vote = _measure(np, a.astype(float), b.astype(float), sky)
                except FloatingPointError:
                    pass
            results.append(vote)
    votes, ratios = zip(*results)
    label = "REVIEW"
    if None not in votes:
        if not any(votes):
            label = "NO_VETO"
        elif sum(votes) >= 3 and sum(r / 2 for r in sorted(ratios)[1:3]) < 1:
            label = "COMPACT"
    return label, votes, ratios
