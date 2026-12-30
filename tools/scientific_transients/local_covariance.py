"""Empirical background diagnostics on registered, matched blank apertures.

Each row must refer to the same sky patch across epochs. Supply disjoint
patches selected independently of the differences under study. The caller
owns masks, registration, flux units, photometric scaling and provenance.
No missing covariance is assumed to vanish in the full sample estimate.
"""
def local_covariance(patches, weights):
    """Compare pixel-diagonal and one-pixel lag estimates to sample covariance.

    patches: [patch, epoch, y, x]. weights: common signed [y, x] aperture.
    All patches must have complete support. Truncation need not preserve
    positive semidefiniteness. Never use these diagnostics as uncertainties
    for detection or as evidence of calibration.
    """
    return _estimate(patches, weights, per_epoch=False)


def operator_covariance(patches, operators):
    """Estimate on registered pixels BEFORE matching PSFs.

    Apply one signed adjoint aperture per epoch, e.g. aperture_operators
    with identical geometry and full support across patches. Input shape
    is [patch, epoch, y, x], operators [epoch, y, x]. Lag one now refers
    to the input grid. Truncation does not commute with convolution.
    """
    return _estimate(patches, operators, per_epoch=True)


def _estimate(patches, weights, *, per_epoch):
    import numpy as np

    def checked(value):
        if np.ma.isMaskedArray(value):
            raise ValueError('MASKED_INPUT')
        raw = np.asarray(value)
        if raw.dtype.kind not in 'iuf':
            raise ValueError('REAL_INPUT_REQUIRED')
        data = raw.astype(np.float64, copy=False)
        if not np.isfinite(data).all():
            raise ValueError('INCOMPLETE_SUPPORT')
        return data

    p, w = checked(patches), checked(weights)
    if (p.ndim != 4 or p.shape[0] < 2 or p.shape[1] < 2
            or w.shape != p.shape[1 if per_epoch else 2:] or min(w.shape) < 2):
        raise ValueError('PATCH_SHAPE')
    n = len(p)
    with np.errstate(over='raise', invalid='raise', divide='raise'):
        axes = (-2, -1)
        if not ((w.max(axis=axes) > 0).all() and (w.min(axis=axes) < 0).all()
                and (abs(w.sum(axis=axes)) <= 1e-12 * np.abs(w).sum(axis=axes)).all()):
            raise ValueError('BACKGROUND_WEIGHTS')
        a = (p - p.mean(axis=0)) * w

        def cross(x, y):
            return np.einsum('niyx,njyx->ij', x, y) / (n - 1)

        diagonal = cross(a, a)
        near = diagonal.copy()
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            y = slice(0, w.shape[-2] - dy)
            x = slice(max(0, -dx), w.shape[-1] - max(0, dx))
            term = cross(a[:, :, y, x],
                         a[:, :, dy:, x.start + dx:x.stop + dx])
            near += term + term.T
        sums = a.sum(axis=(2, 3))
        full = sums.T @ sums / (n - 1)
        if not all(np.isfinite(m).all() for m in (diagonal, near, full)):
            raise ValueError('NONFINITE_ESTIMATE')
        return {'patches': n, 'pixelDiagonal': diagonal, 'lagOne': near,
                'lagOneMinEigenvalue': float(np.linalg.eigvalsh(near)[0]),
                'sample': full, 'scientificValidation': 'NOT_VALIDATED'}
