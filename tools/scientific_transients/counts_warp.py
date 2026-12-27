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
