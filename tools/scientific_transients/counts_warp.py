"""Offline resampling of calibrated counts. No FITS access or dispatch."""
from itertools import product


def decam_invalid(dq, weights):
    """Combine co-registered DECam flags and weights before interpolation."""
    import numpy as np

    if any(np.ma.isMaskedArray(x) for x in (dq, weights)):
        raise ValueError('explicit unmasked planes required')
    flags, values = np.asarray(dq), np.asarray(weights)
    if (flags.ndim != 2 or min(flags.shape) < 2 or values.shape != flags.shape
            or flags.dtype.kind not in 'iu' or values.dtype.kind not in 'iuf'):
        raise ValueError('invalid DECam quality planes')
    return (flags != 0) | ~np.isfinite(values) | (values <= 0)


def place_master(master, detector_shape, *, origin_yx):
    """Translate a calibration plane into detector coordinates without resampling.

    origin_yx is the verified detector location of master[0, 0]. The caller
    must check master identity, orientation and offset for each input plane.
    No offset is inferred from size. NaN outside the overlap causes rejection
    in difference_shared_calibration. Use explicit NaN for bad master pixels.
    """
    import numpy as np

    plane = np.asarray(master)
    if (np.ma.isMaskedArray(master) or plane.ndim != 2 or min(plane.shape) < 1
            or plane.dtype.kind not in 'iuf'):
        raise ValueError('invalid calibration plane')
    for pair in (detector_shape, origin_yx):
        if (type(pair) not in (tuple, list) or len(pair) != 2
                or any(type(v) is not int and not isinstance(v, np.integer) for v in pair)):
            raise ValueError('expected two integer coordinates')
    height, width = map(int, detector_shape)
    y, x = map(int, origin_yx)
    top, left = max(0, y), max(0, x)
    bottom, right = min(height, y + plane.shape[0]), min(width, x + plane.shape[1])
    if bottom <= top or right <= left:
        raise ValueError('empty detector overlap')
    result = np.full((height, width), np.nan)
    result[top:bottom, left:right] = plane[top-y:bottom-y, left-x:right-x]
    return result


def warp_decam_counts(image, dq, weights, centers_yx, linear_xy):
    """Register DECam counts, propagating rejected input support."""
    return warp_counts(image, decam_invalid(dq, weights), centers_yx, linear_xy)


def warp_counts(image, mask, centers_yx, linear_xy):
    """Return flat (counts, invalid) arrays for N output pixel centers.

    centers_yx is 2 x N in zero-based input coordinates. Row-vector offsets
    [dx, dy] @ linear_xy in input pixels correspond to one output offset.
    Midpoint quadrature integrates the bilinear field, not pixel polygons.
    Use for near-scale registration, not arbitrary downsampling. Discard
    invalid pixels and propagate that mask through downstream filter support.
    """
    import numpy as np
    from scipy.ndimage import map_coordinates

    if any(np.ma.isMaskedArray(a) for a in (image, mask, centers_yx, linear_xy)):
        raise ValueError('supply plain arrays and an explicit boolean mask')
    raw = np.asarray(image)
    bad = np.asarray(mask)
    centers = np.asarray(centers_yx)
    matrix = np.asarray(linear_xy)
    if (raw.ndim != 2 or min(raw.shape) < 2 or bad.shape != raw.shape
            or bad.dtype.kind != 'b' or matrix.shape != (2, 2)
            or centers.ndim != 2 or centers.shape[0] != 2
            or any(a.dtype.kind not in 'iuf' for a in (raw, centers, matrix))):
        raise ValueError('invalid image, mask or affine geometry')
    matrix = matrix.astype(float)
    centers = centers.astype(float, copy=False)
    if not np.isfinite(matrix).all() or not np.isfinite(centers).all():
        raise ValueError('nonfinite geometry')
    scales = np.linalg.svd(matrix, compute_uv=False)
    if scales[-1] < 0.5 or scales[0] > 2:
        raise ValueError('unsupported scale')
    weight = abs(np.linalg.det(matrix)) / 16
    data = raw.astype(float, copy=False)
    rejected = bad | ~np.isfinite(data)
    if not np.isfinite(data).all():
        data = np.where(np.isfinite(data), data, 0.)
    flags = rejected.astype(float)
    result = np.zeros(centers.shape[1])
    invalid = np.zeros(result.shape, dtype=bool)
    for offset in product((-.375, -.125, .125, .375), repeat=2):
        loc = centers + (offset @ matrix)[::-1, None]
        result += weight * map_coordinates(data, loc, order=1, cval=0.)
        invalid |= map_coordinates(flags, loc, order=1, cval=1.) > 0
    invalid |= ~np.isfinite(result)
    result[invalid] = 0.
    return result, invalid


def warp_counts_noise(image, mask, variance, centers_yx, linear_xy):
    """Return counts, invalid and a sparse factor F for covariance F @ F.T.

    Assumes independent input pixels with explicitly supplied count variances.
    Columns refer to flattened input pixels in C order. Use bounded tiles.
    """
    import numpy as np
    from scipy.sparse import coo_matrix

    var = np.asarray(variance)
    if (np.ma.isMaskedArray(variance) or var.dtype.kind not in 'iuf'
            or var.shape != np.shape(image)):
        raise ValueError('invalid variance plane')
    if np.ma.isMaskedArray(mask) or np.asarray(mask).dtype.kind != 'b' or np.shape(mask) != var.shape:
        raise ValueError('explicit boolean mask required')
    var = var.astype(float, copy=False)
    reject = np.asarray(mask) | ~np.isfinite(var) | (var <= 0)
    counts, invalid = warp_counts(image, reject, centers_yx, linear_xy)
    centers = np.asarray(centers_yx, dtype=float)
    matrix = np.asarray(linear_xy, dtype=float)
    scale = abs(np.linalg.det(matrix)) / 16
    rows = np.flatnonzero(~invalid)
    indices, values = [], []
    for offset in product((-.375, -.125, .125, .375), repeat=2):
        loc = centers[:, rows] + (offset @ matrix)[::-1, None]
        base = np.floor(loc).astype(np.intp)
        frac = loc - base
        for dy, dx in product((0, 1), repeat=2):
            y = np.minimum(base[0]+dy, var.shape[0]-1)
            x = np.minimum(base[1]+dx, var.shape[1]-1)
            coef = scale * (frac[0] if dy else 1-frac[0]) * (frac[1] if dx else 1-frac[1])
            indices.append(y*var.shape[1]+x)
            values.append(coef)
    factor = coo_matrix((np.concatenate(values), (np.tile(rows, len(values)),
                         np.concatenate(indices))), shape=(counts.size, var.size)).tocsr()
    factor.eliminate_zeros()
    # Sum repeated contributions from each source pixel before squaring.
    factor.data *= np.sqrt(var.ravel()[factor.indices])
    if not np.isfinite(factor.data).all():
        raise ValueError('nonfinite noise factor')
    return counts, invalid, factor


def difference_shared_calibration(first, second, *, flat, bias_variance, flat_variance):
    """First-order count difference and sparse noise factor on a common output grid.

    Each exposure is (calibrated counts, invalid mask, independent calibrated
    variance, centers_yx, linear_xy). Caller must verify identical detector
    indexing, shared masters, matching output samples and common photometric
    scale. Model: counts = (raw - bias) / flat. Bias variance is in raw units
    squared, flat variance is absolute (dimensionless). Independent pixel
    errors, independent masters and no other correlations are assumed.
    Returns (difference, invalid, F) with covariance F @ F.T. Column blocks
    are first exposure, second exposure, shared bias and shared flat.
    """
    import numpy as np
    from scipy.sparse import hstack

    planes = (flat, bias_variance, flat_variance)
    if any(np.ma.isMaskedArray(x) or np.asarray(x).dtype.kind not in 'iuf'
           for x in planes):
        raise ValueError('explicit real calibration planes required')
    f, vb, vf = (np.asarray(x, dtype=float) for x in planes)
    if f.ndim != 2 or vb.shape != f.shape or vf.shape != f.shape:
        raise ValueError('inconsistent detector planes')
    reject = (~np.isfinite(f) | (f <= 0) | ~np.isfinite(vb) | (vb < 0)
              | ~np.isfinite(vf) | (vf < 0))

    def factors(exposure):
        image, mask, var, centers, matrix = exposure
        if (np.shape(image) != f.shape or np.shape(mask) != f.shape
                or np.ma.isMaskedArray(mask) or np.asarray(mask).dtype.kind != 'b'):
            raise ValueError('inconsistent detector image or mask')
        bad = reject | np.asarray(mask)
        counts, invalid, noise = warp_counts_noise(image, bad, var, centers, matrix)
        _, _, weights = warp_counts_noise(image, bad | (np.asarray(var) <= 0)
                                         | ~np.isfinite(var), np.ones(f.shape), centers, matrix)
        bias = weights.copy()
        gain = weights.copy()
        idx = weights.indices
        bias.data *= -np.sqrt(vb.ravel()[idx]) / f.ravel()[idx]
        gain.data *= -np.asarray(image, dtype=float).ravel()[idx] / f.ravel()[idx]
        gain.data *= np.sqrt(vf.ravel()[idx])
        return counts, invalid, noise, bias, gain

    a, ma, na, ba, ga = factors(first)
    b, mb, nb, bb, gb = factors(second)
    if a.shape != b.shape:
        raise ValueError('unmatched output samples')
    invalid = ma | mb
    difference = a - b
    difference[invalid] = 0.
    factor = hstack([na, -nb, ba - bb, ga - gb], format='csr')
    factor.data[np.repeat(invalid, np.diff(factor.indptr))] = 0.
    factor.eliminate_zeros()
    if not np.isfinite(difference).all() or not np.isfinite(factor.data).all():
        raise ValueError('nonfinite difference or uncertainty')
    return difference, invalid, factor
