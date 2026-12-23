"""S1 planning only. No observation, selection, qualification or dispatch."""
import math


def _sizes(values):
    if (type(values) is not tuple or not 1 <= len(values) <= 4096
            or any(type(n) is not int or not 1 <= n <= 4096 for n in values)
            or sum(values) > 4096 or sum(values) < 59):
        raise ValueError("Invalid S1 cluster capacities")


def layouts(capacities):
    """Two extremes for 59 hypothetical controls, without assigning visits."""
    _sizes(capacities)
    remaining = 59
    concentrated = []
    for n in sorted(capacities, reverse=True):
        concentrated.append(min(n, remaining))
        remaining -= concentrated[-1]
        if remaining == 0:
            break
    balanced = [0] * len(capacities)
    for _ in range(59):
        j = min((i for i, size in enumerate(capacities) if balanced[i] < size),
                key=lambda i: (balanced[i], -capacities[i]))
        balanced[j] += 1
    return tuple(sorted(filter(None, balanced), reverse=True)), tuple(concentrated)


def upper_zero(sizes, rho):
    """Model sensitivity for zero events in 59 trials, one-sided 95%."""
    _sizes(sizes)
    if sum(sizes) != 59 or type(rho) not in (int, float) or not 0 <= rho <= 1:
        raise ValueError("Expected 59 trials and correlation in [0,1]")
    weights = [1.0 if j == 0 else (1 - rho) / (1 - rho + j * rho)
               for n in sizes for j in range(n)]
    lo, hi = 0.0, 1.0
    for _ in range(64):
        mid = (lo + hi) / 2
        if mid in (lo, hi):
            break
        if math.fsum(math.log1p(-mid * w) for w in weights) > math.log(0.05):
            lo = mid
        else:
            hi = mid
    return hi
