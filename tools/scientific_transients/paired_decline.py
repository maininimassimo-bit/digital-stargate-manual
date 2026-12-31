"""Direct three-epoch flux differences for offline follow-up."""


def measure(frames, epochs, target, controls):
    """Use aligned same-band aperture maps in strictly increasing time order."""
    import numpy as np

    if (type(frames) is not np.ndarray or frames.ndim != 3 or frames.shape[0] != 3
            or frames.dtype.kind != "f" or frames.dtype.itemsize not in (4, 8)
            or np.isinf(frames).any()):
        raise ValueError("expected three floating maps with NaN for missing pixels")
    if (type(epochs) is not tuple or len(epochs) != 3
            or any(type(t) is not float or not np.isfinite(t) for t in epochs)
            or not epochs[0] < epochs[1] < epochs[2]):
        raise ValueError("expected three increasing finite float epochs")
    if type(controls) is not tuple or len(controls) < 3:
        raise ValueError("at least three comparison positions required")
    _, height, width = frames.shape
    points = (target,) + controls
    for p in points:
        if (type(p) is not tuple or len(p) != 2 or any(type(v) is not int for v in p)
                or not (0 <= p[0] < width and 0 <= p[1] < height)):
            raise ValueError("invalid (x, y) position")
    if len(set(points)) != len(points):
        raise ValueError("positions must be distinct")
    stack = frames.astype(np.float64, copy=False)
    x, y = target
    stars = np.array([stack[:, j, i] for i, j in controls])
    if not np.isfinite(stack[:, y, x]).all():
        raise ValueError("target lacks coverage")
    if not np.isfinite(stars).all() or np.any(stars <= 0):
        raise ValueError("comparison flux must be finite and positive")

    rows = []
    with np.errstate(all="raise"):
        ratios = stars / stars[:, :1]
        for omit in (None, *range(len(controls))):
            sample = ratios if omit is None else np.delete(ratios, omit, axis=0)
            gain = np.median(sample, axis=0)
            if not np.isfinite(gain).all() or np.any(gain <= 0):
                raise ValueError("invalid relative scale")
            for i, j in ((0, 1), (1, 2), (0, 2)):
                diff = stack[i] / gain[i] - stack[j] / gain[j]
                valid = diff[np.isfinite(diff)]
                center = np.median(valid)
                scale = 1.4826 * np.median(abs(valid - center))
                if not np.isfinite(scale) or scale <= 0:
                    raise ValueError("degenerate difference scale")
                flux = diff[y, x] - center
                rows.append(dict(
                    omitted=omit, pair=(i, j), gains=(float(gain[i]), float(gain[j])),
                    coverage=int(valid.size), flux=float(flux), score=float(flux / scale),
                    comparison=tuple(float(diff[v, u] - center) for u, v in controls),
                ))
    return dict(epochs=epochs, target=target, controls=controls, rows=rows)
