"""Offline chronology check for the two-session QHY695A pilot."""
from tools.scientific_transients.exposure_bounds import Exposure, offset_ranges


def _fixed(items, count):
    if type(items) not in (tuple, list) or len(items) != count:
        raise ValueError("COUNT")
    return tuple(items)


def pilot_order(sessions, observations, bounds, step):
    """Match manifest hashes to independently timed frames without sorting.

    Return two tuples of exposures in manifest order. Clock drift is checked
    within each session. Both sessions must share a witness time base.
    """
    keys = tuple(key for session in _fixed(sessions, 2)
                 for key in _fixed(session, 104))
    if any(type(key) is not str for key in keys) or len(set(keys)) != 208:
        raise ValueError("BINDING")
    lookup = {}
    for row in _fixed(observations, 208):
        if type(row) is not Exposure or type(row.frame_sha256) is not str:
            raise ValueError("ROW")
        lookup[row.frame_sha256] = row
    if set(lookup) != set(keys):
        raise ValueError("BINDING")
    ordered = tuple(lookup[key] for key in keys)
    blocks = ordered[:104], ordered[104:]
    ranges = [offset_ranges(block, bounds, step) for block in blocks]
    if blocks[0][-1].closed[1] >= blocks[1][0].opened[0]:
        raise ValueError("ORDER")
    if None in ranges:
        raise ValueError("CLOCK")
    return blocks
