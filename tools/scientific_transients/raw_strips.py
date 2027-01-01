"""Offline raw CCD strip diagnostics. No classification or mask clearance."""
from typing import NamedTuple


class Strip(NamedTuple):
    axis: str
    background: float
    scale: float
    central_contrast: float
    runs: tuple  # (scale multiple, inclusive start, inclusive end, DQ codes)


def inspect_strips(raw, dq):
    """Measure both detector axes through the central pixel of a 97x97 patch.

    Caller must register raw ADU and categorical DQ at integer pixel precision
    and check CCD, exposure and mask history. Zero DQ never certifies absence
    of cosmic rays. No result authorizes clearing a prior rejection. The
    thresholds are descriptive, not probabilities. A missing run has None
    endpoints. A run touching +/-48 may extend beyond the patch.
    """
    import numpy as np

    for a, kinds in ((raw, 'iuf'), (dq, 'iu')):
        if (type(a) is not np.ndarray or a.shape != (97, 97)
                or a.dtype.kind not in kinds or a.dtype.itemsize > 8):
            raise ValueError('invalid registered CCD patch')
    if (not np.isfinite(raw).all() or raw.min() < 0 or float(raw.max()) > 2**32-1
            or dq.min() < 0):
        raise ValueError('invalid raw ADU or DQ')
    image = raw.astype(np.float64)
    yy, xx = np.ogrid[-48:49, -47:48]
    outside = yy**2 + xx**2 > 24**2
    results = []
    for axis, a, flags in (('x', image.T, dq.T), ('y', image, dq)):
        delta = a[:, 1:-1] - (a[:, :-2] + a[:, 2:]) / 2
        clear = flags == 0
        sky = delta[outside & clear[:, :-2] & clear[:, 1:-1] & clear[:, 2:]]
        if sky.size < 1000:
            raise ValueError('insufficient background')
        mid = float(np.median(sky))
        scale = float(1.4826 * np.median(abs(sky - mid)))
        if scale <= 0 or not np.isfinite(scale):
            raise ValueError('degenerate background')
        line = delta[:, 47]
        runs = []
        for t in (2, 3, 4, 5):
            above = line > mid + t * scale
            if not above[48]:
                runs.append((t, None, None, ()))
                continue
            left = right = 48
            while left > 0 and above[left - 1]:
                left -= 1
            while right < 96 and above[right + 1]:
                right += 1
            codes = tuple(int(c) for c in np.unique(flags[left:right+1, 47:50]))
            runs.append((t, left - 48, right - 48, codes))
        results.append(Strip(axis, mid, scale, float(line[47:50].mean()), tuple(runs)))
    return tuple(results)
