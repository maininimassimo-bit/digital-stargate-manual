"""Full-detector coverage for offline single-frame trail review."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Coverage:
    status: str
    in_radius: int
    interior: int
    available: int
    matches: tuple[tuple[int, int], ...]


def inspect_trail(distance, masked, accepted):
    """Check all pixel centers within two arcseconds of a prediction.

    Supply a complete float64 arcsecond distance plane, detector exclusion
    mask and all PASS centers (x, y) as Python integers for the same frame.
    Applies only the border and mask preconditions of motion_trails.detect.
    """
    import numpy as np
    from scipy.ndimage import maximum_filter

    if (type(distance) is not np.ndarray or distance.dtype != np.float64
            or distance.ndim != 2 or min(distance.shape) < 49
            or type(masked) is not np.ndarray or masked.dtype != np.bool_
            or masked.shape != distance.shape):
        raise ValueError('PLANES')
    if not np.isfinite(distance).all() or np.any(distance < 0):
        raise ValueError('DISTANCE')
    if type(accepted) not in (tuple, list):
        raise ValueError('CATALOG')
    near = distance <= 2.
    count = int(near.sum())
    near[:24] = near[-24:] = False
    near[:, :24] = near[:, -24:] = False
    interior = int(near.sum())
    blocked = maximum_filter(masked, size=25)
    available = int((near & ~blocked).sum())
    seen = set()
    hits = []
    height, width = distance.shape
    for point in accepted:
        if type(point) is not tuple or len(point) != 2:
            raise ValueError('CENTER')
        x, y = point
        if (type(x) is not int or type(y) is not int
                or not 24 <= x < width-24 or not 24 <= y < height-24
                or point in seen or blocked[y, x]):
            raise ValueError('INCONSISTENT_CENTER')
        seen.add(point)
        if near[y, x]:
            hits.append(point)
    if not count:
        status = 'NO_CENTER'
    elif not interior:
        status = 'BORDER'
    elif not available:
        status = 'MASKED'
    elif not hits:
        status = 'UNMATCHED'
    elif len(hits) == 1:
        status = 'SINGLE'
    else:
        status = 'MULTIPLE'
    return Coverage(status, count, interior, available, tuple(sorted(hits)))
