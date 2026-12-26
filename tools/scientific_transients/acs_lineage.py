"""Group ACS triplets by declared calibration ancestors. Offline diagnostics only."""

from collections import defaultdict
import re


def _ids(values, size=None):
    if (type(values) is not list or not values or (size and len(values) != size)
            or not all(type(v) is str and re.fullmatch("j[a-z0-9]{8}", v) for v in values)
            or len(set(values)) != len(values)):
        raise ValueError("ACS_ROOTNAMES")
    return set(values)


def calibration_groups(triplets):
    """Return connected components in input order, using zero-based row indices."""
    if type(triplets) is not list or not triplets:
        raise ValueError("ACS_TRIPLETS")
    uses = defaultdict(list)
    science = set()
    all_bias, all_dark = set(), set()
    for index, row in enumerate(triplets):
        if type(row) is not dict or set(row) != {"science", "bias", "dark"}:
            raise ValueError("ACS_FIELDS")
        exposures = _ids(row["science"], 3)
        if exposures & science:
            raise ValueError("ACS_REUSED_SCIENCE")
        science.update(exposures)
        bias, dark = _ids(row["bias"]), _ids(row["dark"])
        all_bias.update(bias)
        all_dark.update(dark)
        if bias & all_dark or dark & all_bias:
            raise ValueError("ACS_CONFLICTING_ROLES")
        for root in bias | dark:
            uses[root].append(index)
    if science.intersection(uses):
        raise ValueError("ACS_SCIENCE_AS_CALIBRATION")

    neighbors = [set() for _ in triplets]
    for indices in uses.values():
        first = indices[0]
        for other in indices[1:]:
            neighbors[first].add(other)
            neighbors[other].add(first)
    seen, groups = set(), []
    for index in range(len(triplets)):
        if index in seen:
            continue
        pending, group = [index], []
        seen.add(index)
        while pending:
            current = pending.pop()
            group.append(current)
            for other in neighbors[current] - seen:
                pending.append(other)
                seen.add(other)
        groups.append(sorted(group))
    return dict(groups=groups, distinctCalibrationInputs=len(uses),
                sharedCalibrationInputs=sum(len(v) > 1 for v in uses.values()),
                independenceVerified=False, qualified=False)
