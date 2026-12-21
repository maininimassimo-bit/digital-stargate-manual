"""Descriptive R08 evidence for one preselected four-detection hypothesis."""

from dataclasses import dataclass
from math import fsum, isfinite
from statistics import median


@dataclass(frozen=True)
class TrackEvidence:
    fractions: tuple[float, ...]
    fixed_pixel: bool
    shape_pass: bool
    match_counts: tuple[int, ...]

    @property
    def review_candidate(self):
        return self.shape_pass and self.match_counts == (1, 1, 1, 1)


def concentration(pixels):
    """Peak over positive flux in a 13x13 row-major stamp after sky removal."""
    if type(pixels) not in (tuple, list) or len(pixels) != 169:
        raise ValueError("STAMP")
    if any(type(x) not in (float, int) or not -1e100 <= x <= 1e100 for x in pixels):
        raise ValueError("PIXEL")
    sky = median(float(x) for i, x in enumerate(pixels)
                 if (i // 13 - 6)**2 + (i % 13 - 6)**2 >= 30)
    peak = float(max(pixels)) - sky
    flux = fsum(max(0.0, float(x) - sky) for x in pixels)
    if not isfinite(flux) or flux <= 0:
        raise ValueError("NO_POSITIVE_FLUX")
    return peak / flux


def _pixel(key, frame):
    if type(key) is not str or len(key) > 128:
        raise ValueError("KEY")
    parts = key.split(":")
    if len(parts) != 3 or parts[0] != str(frame) or any(
        not x.isascii() or not x.isdecimal() or str(int(x)) != x for x in parts[1:]
    ):
        raise ValueError("KEY")
    return tuple(map(int, parts[1:]))


def evaluate(originals, checks):
    """Use four original (frame ID, key, stamp) and four (frame ID, keys) rows.

    The caller supplies a selected triple plus its unique fourth detection,
    centered stamps and independent associations in time order. Frame IDs
    are distinct positive integers. Keys are frame:x:y. Callers must verify
    provenance, coverage, astrometry and times. No ephemeris is an input.
    Fixed pixel and multiplicity are evidence, never automatic rejection or
    object identification. Retain all returned records, including non-passes.
    """
    for group, size in ((originals, 3), (checks, 2)):
        if type(group) not in (tuple, list) or len(group) != 4 or any(
            type(row) not in (tuple, list) or len(row) != size for row in group
        ):
            raise ValueError("ROWS")
    frames = [row[0] for row in (*originals, *checks)]
    if any(type(i) is not int or not 0 < i < 2**63 for i in frames) or len(set(frames)) != 8:
        raise ValueError("FRAMES")
    positions = {_pixel(key, frame) for frame, key, _ in originals}
    fractions = tuple(concentration(p) for _, _, p in originals)
    counts = []
    for frame, keys in checks:
        if type(keys) not in (list, tuple) or len(keys) > 100_000:
            raise ValueError("MATCHES")
        if len({_pixel(k, frame) for k in keys}) != len(keys):
            raise ValueError("DUPLICATE")
        counts.append(len(keys))
    return TrackEvidence(fractions, len(positions) == 1, median(fractions) <= 0.15, tuple(counts))
