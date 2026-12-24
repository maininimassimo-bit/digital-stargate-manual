"""Exploratory signed measurements at one combined peak. No dispatch."""
from itertools import product

from tools.scientific_transients.peak_pairs import _number


def _xy(position):
    if (type(position) is not list or len(position) != 2 or
            not all(_number(a) and abs(a) <= 10 for a in position)):
        raise ValueError("LOCAL_XY")
    return position


def measure(image, invalid, xy, sigma):
    """Use a 101-square [y,x] difference patch and offsets from pixel (50,50).

    Input mask must already include the support of all upstream operations.
    Return signed Gaussian amplitude with fitted background plane and
    bilinearly interpolated center score in scaled local MAD units.
    """
    import numpy as np

    x, y = _xy(xy)
    if not _number(sigma) or not 1 <= sigma <= 8:
        raise ValueError("SIGMA_PIXELS")
    if any(type(a) is not np.ndarray or a.shape != (101, 101)
           for a in (image, invalid)):
        raise ValueError("PATCH")
    if invalid.dtype.kind != 'b' or image.dtype.kind not in 'iuf':
        raise ValueError("DTYPE")
    yy, xx = np.mgrid[-50:51, -50:51]
    dx, dy = xx-x, yy-y
    fit = dx**2 + dy**2 <= 144
    sky = np.maximum(abs(xx), abs(yy)) <= 14
    support = fit | sky
    z = image.astype(float, copy=False)
    if invalid[support].any() or not np.isfinite(z[support]).all():
        raise ValueError("SUPPORT")
    center = np.median(z[sky])
    scale = 1.4826 * np.median(abs(z[sky] - center))
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("SCALE")
    model = np.exp(-.5*(dx[fit]**2 + dy[fit]**2)/sigma**2)/(2*np.pi*sigma**2)
    design = np.column_stack([model, np.ones(model.size), dx[fit], dy[fit]])
    coef, _, rank, _ = np.linalg.lstsq(design, z[fit]-center, rcond=None)
    i, j = int(x//1), int(y//1)
    u, v = x-i, y-j
    patch = z[50+j:52+j, 50+i:52+i]
    score = np.array([1-v, v]) @ ((patch-center)/scale) @ np.array([1-u, u])
    if rank != 4 or not np.isfinite(coef).all() or not np.isfinite(score):
        raise ValueError("FIT")
    return dict(xy=[x, y], flux=float(coef[0]), score=float(score))


def persistence(references, observations, peak, rows, threshold):
    """Report support across four labelled differences. No decision threshold default."""
    if any(type(a) is not list or len(a) != 2 for a in (references, observations)):
        raise ValueError("FRAME_IDS")
    frames = references + observations
    if (any(type(i) is not int or not 0 < i < 2**53 for i in frames)
            or len(set(frames)) != 4):
        raise ValueError("FRAME_IDS")
    if type(peak) is not dict or set(peak) != {"xy", "sign", "score"}:
        raise ValueError("PEAK")
    sign = peak["sign"]
    xy = _xy(peak["xy"])
    if (type(sign) is not int or sign not in (-1, 1)
            or not _number(peak["score"]) or peak["score"] <= 3):
        raise ValueError("COMBINED_PEAK")
    if not _number(threshold) or threshold < 0:
        raise ValueError("THRESHOLD")
    if type(rows) is not list or len(rows) != 4:
        raise ValueError("ROWS")
    support = {}
    for row in rows:
        if type(row) is not dict or set(row) != {"earlier", "later", "xy", "flux", "score"}:
            raise ValueError("ROW")
        pair = row["earlier"], row["later"]
        if (any(type(i) is not int for i in pair) or pair in support or
                pair not in product(references, observations)):
            raise ValueError("PAIR")
        if _xy(row["xy"]) != xy or not all(_number(row[k]) for k in ("flux", "score")):
            raise ValueError("MEASUREMENT")
        support[pair] = sign*row["flux"] > 0 and sign*row["score"] > threshold
    a, b = references
    c, d = observations
    return dict(allFour=all(support.values()),
                disjointCount=int(support[a, c] and support[b, d])
                + int(support[a, d] and support[b, c]),
                supportedPairs=[list(pair) for pair in sorted(support) if support[pair]])
