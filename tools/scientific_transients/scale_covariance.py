"""Offline empirical uncertainty of a median relative photometric scale."""
from collections import Counter
from itertools import combinations_with_replacement, islice
from math import factorial, prod


def scale_moments(offsets):
    """Resample aligned comparison stars jointly across columns.

    Input rows are the same stars in all columns. Each column contains
    2.5 log10(flux) minus zeropoint, relative to a fixed reference epoch,
    for one epoch and aperture. The caller verifies identities and units.
    The multiplicative correction acts on zeropoint-normalized flux.
    Returned moments describe star sampling conditional on the supplied data,
    not detector noise, spatial transfer, or total detection uncertainty.
    """
    import numpy as np

    if np.ma.isMaskedArray(offsets):
        raise ValueError('MASKED_SCALE')
    raw = np.asarray(offsets)
    if (raw.ndim != 2 or raw.dtype.kind not in 'iuf'
            or not 3 <= raw.shape[0] <= 11 or not 1 <= raw.shape[1] <= 15):
        raise ValueError('SCALE_SAMPLE')
    data = raw.astype(np.float64, copy=False)
    if not np.isfinite(data).all():
        raise ValueError('NONFINITE_SCALE')

    n, width = data.shape
    samples = combinations_with_replacement(range(n), n)
    total = 0
    size = 2 * width
    first = np.zeros(size)
    second = np.zeros((size, size))

    def transform(mag):
        factor = np.power(10., -0.4 * mag)
        if not (factor > 0).all():
            raise ValueError('INVALID_SCALE_FACTOR')
        return np.concatenate((mag, factor), axis=-1)

    with np.errstate(over='raise', invalid='raise', under='raise'):
        point = transform(np.median(data, axis=0))
        # Center before accumulating moments to retain small differences.
        while True:
            batch = list(islice(samples, 2048))
            if not batch:
                break
            weights = np.array([
                factorial(n) // prod(factorial(k) for k in Counter(row).values())
                for row in batch
            ], dtype=np.int64)
            total += int(weights.sum())
            delta = transform(np.median(data[np.asarray(batch)], axis=1)) - point
            weighted = delta * weights[:, None]
            first += weighted.sum(axis=0)
            second += weighted.T @ delta
        if total != n ** n:
            raise ArithmeticError('INCOMPLETE_SCALE_ENUMERATION')
        bias = first / total
        cov = second / total - np.outer(bias, bias)
        cov = (cov + cov.T) / 2
        if not all(np.isfinite(arr).all() for arr in (point, bias, cov)):
            raise ValueError('NONFINITE_MOMENT')
        # Vector order is all magnitude offsets then all flux factors.
        return {'point': point, 'bias': bias, 'covariance': cov,
                'orderedDraws': total, 'scientificValidation': 'NOT_VALIDATED'}
