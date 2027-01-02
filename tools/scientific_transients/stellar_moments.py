"""Offline monochrome stellar moments in detector coordinates. No veto."""


def quadrupole(stamp, invalid):
    """Return (real, imaginary) or None for an unusable 49x49 raw DN stamp.

    Caller checks isolation, exposure identity and mask provenance. The
    center is a supplied peak, x increases right and y down. Raw values
    outside (0, 65000) disqualify the stamp. No background subtraction
    or resampling should be applied upstream.
    """
    import numpy as np

    if (type(stamp) is not np.ndarray or stamp.shape != (49, 49)
            or stamp.dtype.kind not in "iuf"):
        raise ValueError("STAMP")
    if (type(invalid) is not np.ndarray or invalid.dtype.kind != "b"
            or invalid.shape != stamp.shape):
        raise ValueError("MASK")
    if (invalid.any() or not np.isfinite(stamp).all()
            or stamp.min() <= 0 or stamp.max() >= 65000):
        return None
    data = stamp.astype(float, copy=False)
    y, x = np.mgrid[-24:25, -24:25]
    radius = np.hypot(y, x)
    outer = data[radius >= 18]
    sky = np.median(outer)
    noise = 1.4826 * np.median(abs(outer - sky))
    if noise <= 0 or data[radius <= 5].max() - sky < 10 * noise:
        return None
    weight = np.maximum(data - sky - 2 * noise, 0) * (radius <= 12)
    if np.count_nonzero(weight) < 2:
        return None
    weight /= weight.sum()
    z = x + 1j*y
    z -= (weight*z).sum()
    trace = (weight*abs(z)**2).sum()
    if trace <= 0:
        return None
    q = (weight*z**2).sum() / trace
    return float(q.real), float(q.imag)


def summarize(moments):
    """Aggregate one quadrant. Supply each usable star once as a row.

    Return None below ten stars. Coherence weights axial directions by
    quadrupole magnitude. Angle is modulo 180 degrees in detector axes.
    Undefined directions and undefined coherence are reported as None.
    """
    import numpy as np

    if (type(moments) is not np.ndarray or moments.ndim != 2
            or moments.shape[1] != 2 or moments.dtype.kind not in "iuf"
            or not np.isfinite(moments).all() or (abs(moments.astype(float)) > 1+1e-12).any()):
        raise ValueError("MOMENTS")
    v = moments.astype(float, copy=False)
    q = v[:, 0] + 1j*v[:, 1]
    strength = abs(q)
    if (strength > 1+1e-12).any():
        raise ValueError("MOMENT_NORM")
    if len(q) < 10:
        return None
    mean = q.mean()
    scale = strength.mean()
    return dict(count=len(q), medianMagnitude=float(np.median(strength)),
                coherence=float(abs(mean)/scale) if scale > 1e-12 else None,
                angleDegrees=float(np.angle(mean, deg=True)/2) if abs(mean) > 1e-12 else None)
