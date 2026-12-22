"""R08 diagnostic on already associated peaks. Never prune the input catalog."""


def peak_supported(valid, width):
    """Check a centered local maximum's full post-mask search footprint.

    Supply a 3x3 or 9x9 boolean stamp from the *same* plane used to find
    the peak. Pad outside the detector with False. Do not recenter.
    """
    if type(width) is not int or width not in (3, 9):
        raise ValueError("WIDTH")
    if (type(valid) not in (tuple, list) or len(valid) != width
            or any(type(row) not in (tuple, list) or len(row) != width
                   for row in valid)):
        raise ValueError("SHAPE")
    if any(type(x) is not bool for row in valid for x in row):
        raise ValueError("MASK")
    if not valid[width//2][width//2]:
        raise ValueError("INVALID_PEAK")
    return all(all(row) for row in valid)


def unsupported_peaks(training, matches, stamps, width):
    """Return unsupported keys on a resolved predict_six / associate_six path.

    Require each supplied future epoch to have exactly one association.
    The input mapping contains post-mask stamps indexed by peak key.
    An empty result concerns support only, not track validity.
    """
    if (type(training) is not tuple or len(training) != 6
            or type(matches) is not tuple or not 1 <= len(matches) <= 4
            or any(type(epoch) is not tuple or len(epoch) != 1 for epoch in matches)):
        raise ValueError("UNRESOLVED")
    keys = training + tuple(epoch[0] for epoch in matches)
    if (any(type(k) is not str or not 1 <= len(k) <= 128 or k.strip() != k
            for k in keys) or len(set(keys)) != len(keys)):
        raise ValueError("IDENTITY")
    if type(stamps) is not dict or any(k not in stamps for k in keys):
        raise ValueError("MISSING_SUPPORT")
    return tuple(k for k in keys if not peak_supported(stamps[k], width))
