"""Diagnostic for joint positive peaks from dual_band.rank_pair."""


def _vote(np, stamp, seeing):
    y, x = np.mgrid[-8:9, -8:9]
    sky = stamp[x*x + y*y >= 36]
    level = np.median(sky)
    noise = 1.4826 * np.median(abs(sky - level))
    if noise <= 0:
        return None
    j, i = np.unravel_index(np.argmax(stamp[5:12, 5:12]), (7, 7))
    j += 5
    i += 5
    peak = stamp[j, i] - level
    wing = max(stamp[j-1, i], stamp[j+1, i], stamp[j, i-1], stamp[j, i+1]) - level
    minimum = np.exp(-0.5 * (2.355 / seeing)**2)
    return bool(peak > 10 * noise and wing + 4 * noise < peak * minimum)


def screen(stamps, invalid, fwhm):
    """Four raw 17x17 stamps, boolean exclusion maps and FWHM in pixels.

    Caller projects the same peak to g1,g2,r1,r2 and verifies identities.
    NO_VETO is not a classification. Any missing vote requires review.
    """
    import numpy as np

    if any(type(a) is not np.ndarray for a in (stamps, invalid, fwhm)):
        raise ValueError("plain arrays required")
    if stamps.shape != (4, 17, 17) or invalid.shape != stamps.shape or fwhm.shape != (4,):
        raise ValueError("expected four stamps, four masks and four widths")
    if invalid.dtype.kind != "b" or any(
        a.dtype.kind != "f" or a.dtype.itemsize not in (4, 8) for a in (stamps, fwhm)
    ):
        raise ValueError("expected boolean exclusion maps and float32 or float64 data")
    votes = []
    lower = float(fwhm.dtype.type(1.4))
    for stamp, mask, width in zip(stamps, invalid, fwhm):
        if mask.any() or not np.isfinite(stamp).all() or not lower <= float(width) <= 5:
            votes.append(None)
            continue
        try:
            with np.errstate(over="raise", invalid="raise", divide="raise"):
                votes.append(_vote(np, stamp.astype(np.float64, copy=False), float(width)))
        except FloatingPointError:
            votes.append(None)
    if None in votes:
        return "REVIEW", tuple(votes)
    return ("VETO" if sum(votes) >= 2 else "NO_VETO"), tuple(votes)
