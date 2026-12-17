"""Bound the sensitivity of an F06 pair gain to the light-monitor ratio."""
from fractions import Fraction


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def moments(a, b, np):
    x, y = a.astype(np.int64).ravel(), b.astype(np.int64).ravel()
    n = x.size
    sx, sy = int(x.sum()), int(y.sum())
    xx, xy, yy = int(x @ x), int(x @ y), int(y @ y)
    return (Fraction(sx, n), Fraction(sy, n),
            Fraction(xx*n-sx*sx, n*n), Fraction(xy*n-sx*sy, n*n),
            Fraction(yy*n-sy*sy, n*n))


def pair_moments(flat, dark, np):
    arrays = (*flat, *dark)
    require(len(flat) == len(dark) == 2 and arrays[0].ndim == 2 and
            2 <= arrays[0].size <= 100_000_000 and all(
                a.shape == arrays[0].shape and a.dtype.kind == "u" and a.dtype.itemsize == 2
                for a in arrays), "F06_GAIN_RAW_GEOMETRY")
    require(all(int(a.min()) > 0 and int(a.max()) < 65535 for a in arrays),
            "F06_GAIN_CLIPPING_RAIL")
    f, d = moments(*flat, np), moments(*dark, np)
    s1, s2, a, b, c = (x-y for x, y in zip(f, d, strict=True))
    require(s1 > 0 and s2 > 0, "F06_GAIN_NONPOSITIVE_SIGNAL")
    return s1, s2, a, b, c


def gain_at(stats, q):
    s1, s2, a, b, c = stats
    return (a - 2*b*q + c*q*q) / (s1 + s2*q*q)


def bounds(stats, lo, hi, pieces=32):
    s1, s2, a, b, c = stats
    require(s1 > 0 and s2 > 0 and 0 < lo <= hi and
            type(pieces) is int and 1 <= pieces <= 256, "F06_GAIN_RATIO_BOUNDS")
    edges = [lo + i*(hi-lo)/pieces for i in range(pieces+1)]
    # The quadratic numerator and denominator share the Bernstein basis.
    # All coefficients of the denominator are positive, so their coefficient
    # ratios enclose the quotient on each subinterval.
    candidates = [gain_at(stats, q) for q in edges]
    candidates.extend((a - b*(x+y) + c*x*y)/(s1+s2*x*y)
                      for x, y in zip(edges, edges[1:]))
    return min(candidates), max(candidates)


def pair(flat, dark, lower_first, upper_first, lower_second, upper_second,
         max_relative_span, np):
    """Use exact positive signal bounds from the approved monitor calculation."""
    inputs = (lower_first, upper_first, lower_second, upper_second, max_relative_span)
    require(all(isinstance(x, Fraction) for x in inputs) and
            0 < lower_first <= upper_first and 0 < lower_second <= upper_second and
            0 < max_relative_span, "F06_GAIN_UNPINNED_MONITOR_BOUNDS")
    lo, hi = lower_first/upper_second, upper_first/lower_second
    stats = pair_moments(flat, dark, np)
    low_gain, high_gain = bounds(stats, lo, hi)
    require(low_gain > 0, "F06_GAIN_NONPOSITIVE_BOUND")
    span = 2*(high_gain-low_gain)/(high_gain+low_gain)
    require(span <= max_relative_span, "F06_GAIN_MONITOR_INTERVAL_TOO_WIDE")
    return dict(ratioLower=lo, ratioUpper=hi, gainLowerADUPerElectron=low_gain,
                gainUpperADUPerElectron=high_gain,
                gainWithoutIlluminationCorrection=gain_at(stats, Fraction(1)),
                conditionalRelativeSpan=span)
