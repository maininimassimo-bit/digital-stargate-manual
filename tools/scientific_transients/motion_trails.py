"""Offline discovery on native DECam development planes. No ephemeris input."""
from typing import NamedTuple


class Trail(NamedTuple):
    x: int
    y: int
    ux: float
    uy: float
    status: str
    weaker_side: float | None
    threshold: float | None


def _scale(values):
    import numpy as np

    if not values.size:
        raise ValueError('EMPTY_SUPPORT')
    center = np.median(values)
    sigma = 1.4826 * np.median(abs(values - center))
    if not np.isfinite(sigma) or sigma <= 0:
        raise ValueError('DEGENERATE_SCALE')
    return center, sigma


def _measure(image, masked, x, y, ux, uy):
    import numpy as np

    yy, xx = np.mgrid[-13:14, -13:14]
    region = np.s_[y-13:y+14, x-13:x+14]
    along = xx * ux + yy * uy
    across = np.abs(yy * ux - xx * uy)
    center = (abs(along) <= 2.5) & (across <= 2.5)
    sky = (across >= 6) & (across <= 10) & (abs(along) <= 11)
    sides = [(sign * along >= 6) & (sign * along <= 11) & (across <= 2.5)
             for sign in (-1, 1)]
    if masked[region][sky | center | sides[0] | sides[1]].any():
        return Trail(x, y, ux, uy, 'MASKED', None, None)
    z = image[region].astype(float)
    bg = np.median(z[sky])
    noise = np.median(abs(z[sky] - bg)) * 1.4826
    low = min(np.mean(z[g]) - bg for g in sides)
    threshold = max(.25 * (np.mean(z[center]) - bg), .5 * noise)
    return Trail(x, y, ux, uy, 'PASS' if low > threshold else 'WEAK_SIDE',
                 float(low), float(threshold))


def detect(image, masked):
    """Return all peaks, including morphology rejections. True excludes a pixel."""
    import numpy as np
    from scipy.ndimage import gaussian_filter, maximum_filter

    if (type(image) is not np.ndarray or image.ndim != 2 or min(image.shape) < 49
            or image.dtype != np.float32 or type(masked) is not np.ndarray
            or masked.shape != image.shape or masked.dtype != np.bool_):
        raise ValueError('TRAIL_PLANES')
    if not np.isfinite(image[~masked]).all():
        raise ValueError('NONFINITE_SIGNAL')
    med, _ = _scale(image[~masked])
    data = np.where(masked, 0., image - med).astype('f4')
    score = gaussian_filter(data, 1.6) - gaussian_filter(data, 10.)
    valid = ~maximum_filter(masked, size=9)
    valid[:24] = valid[-24:] = False
    valid[:, :24] = valid[:, -24:] = False
    center, noise = _scale(score[valid])
    score = (score - center) / noise
    if not np.isfinite(score).all():
        raise ValueError('NONFINITE_SCORE')
    yy, xx = np.where(valid & (score > 2.) & ~maximum_filter(masked, size=25))
    best = np.full(len(xx), -np.inf)
    orient = np.zeros(len(xx))
    for angle in np.arange(16) * np.pi / 16:
        dx, dy = np.rint(np.outer([np.cos(angle), np.sin(angle)], np.arange(2, 12, 2))).astype(int)
        left = score[yy[:, None] - dy, xx[:, None] - dx].mean(axis=1)
        right = score[yy[:, None] + dy, xx[:, None] + dx].mean(axis=1)
        wings = (score[yy-2*dy[-1], xx-2*dx[-1]] + score[yy+2*dy[-1], xx+2*dx[-1]]) / 2
        response = np.minimum(left, right) - .25 * np.maximum(wings, 0)
        orient[response > best] = angle
        np.maximum(best, response, out=best)
    peak = np.full(score.shape, -np.inf)
    peak[yy, xx] = best
    use = (best >= 2.6) & (maximum_filter(peak, 15)[yy, xx] == best)
    return tuple(_measure(image, masked, int(x), int(y), float(u), float(v))
                 for x, y, u, v in zip(xx[use], yy[use], np.cos(orient[use]), np.sin(orient[use])))
