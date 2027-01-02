"""Exploratory forced photometry. No candidate discovery or dispatch."""


def profile_quartet(pairs, invalid):
    """Measure four registered later-minus-earlier differences per site.

    Both inputs are [4, sites, 29, 29], ordered early0/late0, early0/late1,
    early1/late0, early1/late1. Caller verifies exposure provenance and
    propagates masks through resampling. Reject masked batches. Last output
    row measures the mean difference. Scores are local MAD ratios, not
    probabilities. Offsets are (dy, dx) in input pixels within +/-3.
    Tied maxima use the first row-major index and are flagged separately.
    """
    import numpy as np

    if (type(pairs) is not np.ndarray or pairs.ndim != 4 or
            pairs.shape[0] != 4 or not pairs.shape[1] or
            pairs.shape[2:] != (29, 29) or pairs.dtype.kind not in "iuf"):
        raise ValueError("DIFFERENCES")
    if (type(invalid) is not np.ndarray or invalid.dtype.kind != "b" or
            invalid.shape != pairs.shape or invalid.any()):
        raise ValueError("MASK")
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        z = pairs.astype(float, copy=False)
        if not np.isfinite(z).all():
            raise ValueError("NONFINITE")
        images = np.concatenate((z, z.mean(axis=0, keepdims=True)))
        y, x = np.mgrid[-4:5, -4:5]
        kernel = np.exp(-(x*x + y*y) / 4.5)
        kernel -= kernel.mean()
        kernel /= np.sum(kernel**2)
        windows = np.lib.stride_tricks.sliding_window_view(
            images, (9, 9), axis=(-2, -1))
        grid = np.einsum("...ij,ij->...", windows[..., ::2, ::2, :, :], kernel)
        local = np.einsum("...ij,ij->...", windows[..., 7:14, 7:14, :, :], kernel)
        if not np.isfinite(grid).all() or not np.isfinite(local).all():
            raise ValueError("NONFINITE_RESPONSE")
        y, x = np.mgrid[-10:11:2, -10:11:2]
        annulus = grid[..., x*x + y*y >= 64]
        mid = np.median(annulus, axis=-1)
        noise = 1.4826 * np.median(abs(annulus - mid[..., None]), axis=-1)
        if not (noise > 0).all():
            raise ValueError("ZERO_MAD")
        scores = (grid[..., 5, 5] - mid) / noise
        peaks = local.reshape(5, z.shape[1], 49)
        index = peaks.argmax(axis=-1)
        tied = (peaks == peaks.max(axis=-1, keepdims=True)).sum(axis=-1) > 1
        offsets = np.stack((index // 7 - 3, index % 7 - 3), axis=-1)
        return scores, offsets, tied
