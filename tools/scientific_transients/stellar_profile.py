"""Offline circular Gaussian diagnostics on prior stellar positions."""

import math
from typing import NamedTuple


class Fit(NamedTuple):
    amplitude: float
    sky: float
    dx: float
    dy: float
    sigma: float
    iterations: int
    last_scale: float


def _fit(np, image, seed):
    n = len(image) // 2
    xy = np.arange(-n, n + 1, dtype=float)

    def profile(pos, sigma):
        # Integrate the unit-peak Gaussian over pixel boundaries.
        lo = xy - pos - .5
        hi = lo + 1
        edges = [math.erf(i / (sigma * math.sqrt(2))) for i in [*lo, hi[-1]]]
        val = np.diff(edges) * sigma * math.sqrt(math.pi / 2)
        a = np.exp(-.5 * (lo / sigma)**2)
        b = np.exp(-.5 * (hi / sigma)**2)
        return val, a - b, (val + lo*a - hi*b) / sigma

    sky = np.median(image)
    p = np.array([image[n, n] - sky, sky, 0., 0., seed])
    if p[0] <= 0:
        return None
    for k in range(60):
        amp, bg, x, y, s = p
        u, ux, us = profile(x, s)
        v, vy, vs = profile(y, s)
        g = np.outer(v, u)
        jac = np.stack([
            g, np.ones_like(g), amp*np.outer(v, ux), amp*np.outer(vy, u),
            amp*(np.outer(v, us) + np.outer(vs, u))
        ], axis=-1).reshape(-1, 5)
        residual = (image - bg - amp*g).ravel()
        scale = max(1e-9, 1.4826*np.median(abs(residual - np.median(residual))))
        weight = np.sqrt(np.minimum(1, 1.345*scale / np.maximum(abs(residual), 1e-15)))
        delta, _, rank, _ = np.linalg.lstsq(
            jac * weight[:, None], residual * weight, rcond=None)
        if rank != 5 or not np.isfinite(delta).all():
            return None
        p += delta / max(1, np.max(abs(delta[2:])) / .5)
        if p[0] <= 0 or max(abs(p[2:4])) > 3 or not .4 < p[4] < 5:
            return None
        if max(abs(delta[2:])) < 1e-6 and max(abs(delta[:2])) < 1e-6*p[0]:
            return Fit(*p.tolist(), k+1, float(scale))
    return None


def fit_star(image, *, atol=1e-7):
    """Return two fits and their numerical agreement, never a detection.

    Supply a finite odd square float stamp centered on the prior pixel.
    Offsets use pixel centers, x along columns and y along rows. Amplitude
    is the continuous peak above a constant sky. last_scale is the floored
    residual MAD scale just before the final update. A failed fit is None.
    Agreement compares the first five parameters against the second fit
    at rtol 1e-4. Use atol 1e-4 only to reproduce the M31 diagnostic.
    """
    import numpy as np

    if (type(image) is not np.ndarray or image.ndim != 2
            or image.shape[0] != image.shape[1] or len(image) not in range(13, 26, 2)
            or image.dtype.kind != 'f' or image.itemsize not in (4, 8)
            or not np.isfinite(image).all()):
        raise ValueError("expected finite float32/64 odd square of side 13 to 25")
    if type(atol) is not float or atol not in (1e-7, 1e-4):
        raise ValueError("unsupported diagnostic tolerance")
    fits = []
    with np.errstate(over="raise", divide="raise", invalid="raise", under="ignore"):
        for seed in (1.25, 2.75):
            try:
                fits.append(_fit(np, image.astype(np.float64, copy=False), seed))
            except (FloatingPointError, np.linalg.LinAlgError):
                fits.append(None)
        first, second = fits
        stable = bool(first and second and np.allclose(
            first[:5], second[:5], rtol=1e-4, atol=atol))
    return first, second, stable
