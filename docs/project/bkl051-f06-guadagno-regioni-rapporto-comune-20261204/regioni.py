"""Compare regional F06 gains at one shared, uncertain monitor ratio."""
from fractions import Fraction
from hashlib import sha256
import json
from math import comb
from pathlib import Path
import runpy

BASE = Path(__file__).resolve().parent.parent
SOURCE = BASE/"BKL051-F06-trasferimento-fotonico-M51-20261204"/"protocollo.json"
GAIN = BASE/"BKL051-F06-guadagno-incertezza-monitor-20261204"/"guadagno.py"
SOURCE_SHA = "4c7e960e4a68ed7df25323b8118b79cbbb49b0a448126320dd0e45f71754fd22"
GAIN_SHA = "da89440543b744482d9b3bf46e9c7c7beddfee01867652da9048c6acdeb8d4c9"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, digest):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, "F06_REGIONAL_SOURCE_PIN")
    return raw


def multiply(x, y):
    result = [Fraction(0)] * (len(x)+len(y)-1)
    for i, a in enumerate(x):
        for j, b in enumerate(y):
            result[i+j] += a*b
    return result


def coefficients(poly, left, right):
    """Change the polynomial power basis to Bernstein on [left,right]."""
    degree = len(poly)-1
    shifted = [(right-left)**j * sum(poly[k]*comb(k, j)*left**(k-j)
               for k in range(j, degree+1)) for j in range(degree+1)]
    return [sum(shifted[j]*Fraction(comb(i, j), comb(degree, j))
            for j in range(i+1)) for i in range(degree+1)]


def relative_bounds(region, reference, lo, hi, pieces=24):
    require(0 < lo <= hi and type(pieces) is int and 1 <= pieces <= 128,
            "F06_REGIONAL_RATIO")
    s1, s2, a, b, c = region
    t1, t2, d, e, f = reference
    numerator_region = multiply((a, -2*b, c), (t1, 0, t2))
    numerator_full = multiply((d, -2*e, f), (s1, 0, s2))
    numerator = [2*(x-y) for x, y in zip(numerator_region, numerator_full, strict=True)]
    denominator = [x+y for x, y in zip(numerator_region, numerator_full, strict=True)]
    low, high = None, None
    for i in range(pieces):
        left, right = lo + i*(hi-lo)/pieces, lo + (i+1)*(hi-lo)/pieces
        divisor = coefficients(denominator, left, right)
        require(min(divisor) > 0, "F06_REGIONAL_DENOMINATOR_UNCERTAIN")
        items = [x/y for x, y in zip(coefficients(numerator, left, right), divisor, strict=True)]
        low = min(items) if low is None else min(low, *items)
        high = max(items) if high is None else max(high, *items)
    return low, high


def classify(low, high, threshold):
    if low >= -threshold and high <= threshold:
        return "WITHIN_FOR_ALL_RATIOS"
    if low > threshold or high < -threshold:
        return "OUTSIDE_FOR_ALL_RATIOS"
    return "INCONCLUSIVE_OVER_RATIO_RANGE"


def compare(flat, dark, q_lower, q_upper, threshold, np):
    require(all(isinstance(x, Fraction) for x in (q_lower, q_upper, threshold)) and
            0 < threshold < 2, "F06_REGIONAL_PINNED_LIMIT")
    geometry = json.loads(pinned(SOURCE, SOURCE_SHA))["regions"]
    pinned(GAIN, GAIN_SHA)
    gain = runpy.run_path(str(GAIN))
    require(len(geometry) == 10 and geometry[0]["regionRef"] == "FULL_FRAME" and
            len({r["regionRef"] for r in geometry}) == len(geometry), "F06_REGIONAL_GRID")
    require(len(flat) == len(dark) == 2 and
            all(a.shape == (geometry[0]["height"], geometry[0]["width"]) for a in (*flat, *dark)),
            "F06_REGIONAL_GEOMETRY")
    reference = gain["pair_moments"](flat, dark, np)
    require(gain["bounds"](reference, q_lower, q_upper)[0] > 0, "F06_REGIONAL_FULL_GAIN")
    results = []
    for reg in geometry[1:]:
        sl = np.s_[reg["y"]:reg["y"]+reg["height"], reg["x"]:reg["x"]+reg["width"]]
        stats = gain["pair_moments"](tuple(a[sl] for a in flat), tuple(a[sl] for a in dark), np)
        require(gain["bounds"](stats, q_lower, q_upper)[0] > 0, "F06_REGIONAL_LOCAL_GAIN")
        low, high = relative_bounds(stats, reference, q_lower, q_upper)
        results.append(dict(region=reg["regionRef"], deltaLower=str(low), deltaUpper=str(high),
                            decision=classify(low, high, threshold)))
    return dict(gridSha256=SOURCE_SHA, pairModuleSha256=GAIN_SHA,
                ratioLower=str(q_lower), ratioUpper=str(q_upper), symmetricGapThreshold=str(threshold),
                regions=results, physicalCameraValidated=False, nativeAdmissionRequested=False)
