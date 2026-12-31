"""Offline subpixel fit on three registered discovery score images."""
from typing import NamedTuple


class Track(NamedTuple):
    x: float
    y: float
    dx: float
    dy: float
    status: str


def refine(images, fraction, x, y, dx, dy):
    """Fit start and end corrections jointly. See MOTION_STACK.txt for units."""
    import numpy as np

    if (type(images) not in (tuple, list) or len(images) != 3
            or any(type(a) is not np.ndarray or a.ndim != 2 or a.dtype.kind != 'f'
                   or a.dtype.itemsize not in (4, 8) or a.shape != images[0].shape
                   for a in images)):
        raise ValueError('SCORE_IMAGES')
    if type(fraction) is not float or not 0 < fraction < 1:
        raise ValueError('MIDDLE_FRACTION')
    if any(type(n) is not int or abs(n) > 2**31 for n in (x, y, dx, dy)):
        raise ValueError('GRID_TRACK')

    def unchanged(status):
        return Track(float(x), float(y), float(dx), float(dy), status)

    height, width = images[0].shape
    curvature = np.zeros((4, 4))
    slope = np.zeros(4)
    for f, image in zip((0, fraction, 1), images):
        cx, cy = round(f * dx), round(f * dy)
        i, j = x + cx, y + cy
        if not (1 <= i < width - 1 and 1 <= j < height - 1):
            return unchanged('EDGE')
        p = image[j-1:j+2, i-1:i+2].astype(float)
        if not np.isfinite(p).all():
            return unchanged('MASKED')
        if np.max(abs(p)) > 1e100:
            raise ValueError('SCORE_RANGE')
        grad = np.array([p[1, 2] - p[1, 0], p[2, 1] - p[0, 1]]) / 2
        xy = (p[2, 2] + p[0, 0] - p[0, 2] - p[2, 0]) / 4
        h = np.array([[p[1, 2] + p[1, 0] - 2*p[1, 1], xy],
                      [xy, p[2, 1] + p[0, 1] - 2*p[1, 1]]])
        # Translate the local expansion from the rounded pixel to the track.
        jac = np.array([[1-f, 0, f, 0], [0, 1-f, 0, f]])
        curvature += jac.T @ h @ jac
        slope += jac.T @ (grad + h @ np.array([f*dx - cx, f*dy - cy]))
    try:
        eigen = np.linalg.eigvalsh(curvature)
        if eigen[-1] >= 0 or eigen[-1] >= eigen[0] * 1e-12:
            return unchanged('UNSTABLE')
        delta = np.linalg.solve(-curvature, slope)
    except np.linalg.LinAlgError:
        return unchanged('UNSTABLE')
    if not np.isfinite(delta).all() or max(abs(delta)) > 1:
        return unchanged('OUT_OF_RANGE')
    a, b, c, e = delta.tolist()
    return Track(x + a, y + b, dx + c - a, dy + e - b, 'FITTED')
