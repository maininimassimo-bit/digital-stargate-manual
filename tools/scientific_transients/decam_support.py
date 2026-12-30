"""Offline DECam instcal input masks for calibrated aperture measurements."""


def native_rejection(counts, dq, weight, rejected):
    """Combine co-registered native pixel flags before interpolation.

    Caller checks exposure, CCD, grid and provenance. DQ codes are categorical.
    Weight is a validity check only. Never infer variance or cosmic-ray
    completeness from it. Supply a separate boolean rejection plane even
    when empty. No inputs are modified.
    """
    import numpy as np

    for a, kinds in zip((counts, dq, weight, rejected), ('iuf', 'iu', 'f', 'b')):
        if (type(a) is not np.ndarray or a.ndim != 2 or not a.size
                or a.shape != counts.shape or a.dtype.kind not in kinds):
            raise ValueError('invalid DECam pixel plane')
    from .counts_warp import decam_invalid
    return rejected | ~np.isfinite(counts) | decam_invalid(dq, weight)


def decam_triplet(exposures, psfs, *, shared_input):
    """Adapt three native tiles to registered_triplet, preserving variance.

    Provide (counts, dq, weight, rejected, variance, centers_yx, linear_xy)
    in the same order as the PSFs and shared-input rows. All constraints of
    registered_triplet apply. This diagnostic never accepts a control.
    """
    from .aperture_support import registered_triplet

    if len(exposures) != 3:
        raise ValueError('three exposures required')
    tiles = []
    for image, dq, wt, prior, var, centers, matrix in exposures:
        bad = native_rejection(image, dq, wt, prior)
        tiles.append((image, bad, var, centers, matrix))
    return registered_triplet(tiles, psfs, shared_input=shared_input)
