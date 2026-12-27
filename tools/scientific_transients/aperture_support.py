"""Offline development aperture for three registered detector patches."""


def common_aperture(invalid, support):
    """Return (weights, excluded) on the 25 by 25 valid convolution grid.

    invalid[i] is the 49 by 49 boolean rejection plane after registration.
    support[i] marks every nonzero tap in exposure i's 13 by 13 PSF.
    Each plane is convolved with both OTHER PSFs (convolution, not
    correlation). The three images use the union of excluded samples.
    Supply plain arrays. Outside the invalid masks, finite data and matching
    PSFs must have been checked upstream. No aperture correction is applied.
    """
    import numpy as np

    for array, size in ((invalid, 49), (support, 13)):
        if (type(array) is not np.ndarray or array.dtype.kind != 'b'
                or array.shape != (3, size, size)):
            raise ValueError('expected three plain boolean planes')
    if not support.any(axis=(1, 2)).all():
        raise ValueError('empty PSF support')

    excluded = np.zeros((25, 25), dtype=bool)
    for i, bad in enumerate(invalid):
        for j in ((i + 1) % 3, (i + 2) % 3):
            windows = np.lib.stride_tricks.sliding_window_view(bad, (13, 13))
            bad = windows[..., support[j, ::-1, ::-1]].any(axis=-1)
        excluded |= bad

    y, x = np.indices(excluded.shape) - 12
    rr = x*x + y*y
    core = rr <= 25
    sky = (rr >= 81) & (rr <= 144)
    usable = sky & ~excluded
    if (core & excluded).any() or 2 * usable.sum() < sky.sum():
        raise ValueError('insufficient common aperture support')
    design = np.column_stack((np.ones(usable.sum()), x[usable], y[usable]))
    if np.linalg.matrix_rank(design) != 3:
        raise ValueError('singular sky fit')
    weights = core.astype(float)
    weights[usable] = -core.sum() * np.linalg.pinv(design)[0]
    if not np.allclose([weights.sum(), (weights*x).sum(), (weights*y).sum()],
                       0., atol=1e-9, rtol=0.):
        raise ValueError('sky fit failed moment checks')
    return weights, excluded


def aperture_operators(invalid, psfs):
    """Map each 49x49 patch to an uncorrected common-aperture sum.

    PSFs must be finite nonnegative unit-sum kernels. No clipping, fitting
    or normalization is performed here. The adjoints implement valid
    convolution with the other two PSFs followed by common sky subtraction.
    """
    import numpy as np
    from scipy.signal import convolve2d

    if (type(psfs) is not np.ndarray or psfs.shape != (3, 13, 13)
            or psfs.dtype.kind not in 'iuf'):
        raise ValueError('expected three numeric PSF planes')
    kernels = psfs.astype(float)
    if (not np.isfinite(kernels).all() or (kernels < 0).any()
            or not np.allclose(kernels.sum(axis=(1, 2)), 1., atol=1e-10, rtol=0.)):
        raise ValueError('expected nonnegative unit-sum PSFs')
    weights, excluded = common_aperture(invalid, kernels > 0)
    operators = []
    for i in range(3):
        op = weights
        for j in ((i+1) % 3, (i+2) % 3):
            op = convolve2d(op, kernels[j, ::-1, ::-1], mode='full')
        if np.any(op[invalid[i]] != 0.) or not np.isfinite(op).all():
            raise ValueError('invalid adjoint support')
        operators.append(op)
    return np.stack(operators), excluded


def aperture_covariance(operators, joint_factor):
    """Propagate a sparse joint noise factor to three aperture sums.

    Rows of F are the three 49x49 registered patches stacked in C order.
    Columns identify independent unit-variance noise sources. Use separate
    columns for independent exposures and align shared calibration terms.
    The caller must establish that provenance. Input covariance is F @ F.T.
    Fixed kernels, masks and scales only. No PSF fit uncertainty is added.
    """
    import numpy as np
    from scipy.sparse import csr_matrix, issparse

    if (type(operators) is not np.ndarray or operators.shape != (3, 49, 49)
            or operators.dtype.kind != 'f' or not np.isfinite(operators).all()):
        raise ValueError('invalid aperture operators')
    if (not issparse(joint_factor) or joint_factor.ndim != 2
            or joint_factor.shape[0] != operators.size or joint_factor.shape[1] < 1
            or joint_factor.dtype.kind != 'f'):
        raise ValueError('invalid joint noise factor')
    factor = csr_matrix(joint_factor, dtype=float)
    if not np.isfinite(factor.data).all():
        raise ValueError('nonfinite noise factor')
    rows = np.repeat(np.arange(3), 49*49)
    projection = csr_matrix((operators.astype(float).ravel(),
                             (rows, np.arange(operators.size))), shape=(3, operators.size))
    projection.eliminate_zeros()
    reduced = projection @ factor
    covariance = (reduced @ reduced.T).toarray()
    if not np.isfinite(covariance).all():
        raise ValueError('nonfinite aperture covariance')
    return covariance
