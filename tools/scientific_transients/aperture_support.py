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
