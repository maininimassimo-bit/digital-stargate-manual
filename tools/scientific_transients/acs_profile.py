"""Development only. Fixed-position scores on a native ACS radius-four disk."""

from math import fsum, hypot, isclose, isfinite


def _number(value):
    return type(value) in (float, int) and abs(value) <= 1e50 and isfinite(value)


def _scores(values, errors, usable, profile, *, leave_one_out):
    """Use row-major r<=4 samples. Values are sky-subtracted, on the ERR scale.

    The caller supplies unmodified validity flags as booleans. Masked samples
    do not contribute. The score assumes independent pixel errors and ignores
    uncertainty in the background and template. It is not a significance.
    """
    if any(type(x) not in (tuple, list) or len(x) != 49
           for x in (values, errors, usable, profile)):
        raise ValueError("DISK")
    if any(type(x) is not bool for x in usable):
        raise ValueError("VALIDITY")
    if (any(not _number(x) or x < 0 for x in profile)
            or not isclose(fsum(profile), 1.0, rel_tol=1e-12)):
        raise ValueError("PROFILE")
    indices = [i for i in range(49) if usable[i]]
    if any(not _number(values[i]) or not _number(errors[i]) or errors[i] < 1e-50
           for i in indices):
        raise ValueError("PIXEL")
    if len(indices) < 25:
        return None

    def score(subset):
        noise = hypot(*(profile[i] * errors[i] for i in subset))
        if not noise:
            return None
        return fsum((profile[i] / noise) * values[i] for i in subset)

    full = score(indices)
    wings = score([i for i in indices if i != 24])
    if full is None or wings is None:
        return None
    if leave_one_out:
        # Recompute the remaining energy to avoid catastrophic cancellation
        # when one pixel dominates. Apply coverage to the original mask only.
        minimum = float("inf")
        for excluded in indices:
            remaining = score([i for i in indices if i != excluded])
            if remaining is None:
                return None
            minimum = min(minimum, remaining)
        return dict(full=full, minimum=minimum, centerUsable=usable[24],
                    above=full >= 5, supported=full >= 5 and minimum >= 3)
    return dict(full=full, wings=wings, centerUsable=usable[24],
                above=full >= 5, supported=full >= 5 and wings >= 3)


def profile_scores(values, errors, usable, profile):
    """Compare full and center-excluded scores on a radius-four disk."""
    return _scores(values, errors, usable, profile, leave_one_out=False)


def pixel_support(values, errors, usable, profile):
    """Require full >=5 and >=3 after each single usable pixel exclusion.

    Supply 49 native samples in row-major disk order, sky-subtracted values
    and independent errors on the same scale, booleans and a unit-sum profile.
    None indicates insufficient coverage or a fit without template energy.
    This diagnostic cannot establish significance or reject extended defects.
    """
    return _scores(values, errors, usable, profile, leave_one_out=True)
