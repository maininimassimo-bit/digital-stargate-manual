"""Exploratory line support in a native, unresampled development cutout.

This is not a detection probability or an artifact veto. Moving objects can
also leave lines. Never use these scores to discard a candidate automatically.
"""
import math
from statistics import median


def bilateral_support(counts, rejected, *, center_xy):
    """Measure a 51 x 51 cutout with a specified zero-based subpixel center.

    Supply nested sequences of Python numbers and bools, with all invalid,
    saturated or previously masked pixels marked True. Require complete
    support within 24 pixels. Angles increase from column to row direction.
    The local sky ring overlaps the search area. Five robust sky scales is
    an exploratory contrast cut, not an independent significance estimate.
    """
    if any(len(p) != 51 or any(len(row) != 51 for row in p)
           for p in (counts, rejected)):
        raise ValueError('expected 51 x 51 planes')
    x, y = center_xy
    if not all(type(v) in (float, int) and 24.5 <= v <= 25.5 for v in (x, y)):
        raise ValueError('invalid center')
    sky = []
    samples = []
    for j, row in enumerate(counts):
        for i, value in enumerate(row):
            dx, dy = i-x, j-y
            d2 = dx*dx + dy*dy
            if d2 > 576:
                continue
            if (rejected[j][i] is not False or type(value) not in (int, float)
                    or not math.isfinite(value)):
                raise ValueError('incomplete aperture')
            if d2 >= 289:
                sky.append(value)
            if d2 >= 100:
                samples.append((dx, dy, value))
    background = median(sky)
    scale = 1.4826 * median(abs(v-background) for v in sky)
    if not (math.isfinite(scale) and scale > 0):
        raise ValueError('invalid sky scale')
    points = [(a, b) for a, b, v in samples if v-background > 5*scale]
    best = (0, 0, 0, 0, 0)
    for angle in range(0, 180, 2) if points else ():
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        rotated = [(a*c+b*s, b*c-a*s) for a, b in points]
        for offset in range(-3, 4):
            left, right = set(), set()
            hits = 0
            for along, across in rotated:
                if abs(across-offset) <= 1.5:
                    hits += 1
                    (left if along < 0 else right).add(int(abs(along)//2))
            # Prefer bilateral extent, then total occupied bins, then hits.
            # Larger angle and offset break exact ties deterministically.
            best = max(best, (min(len(left), len(right)), len(left)+len(right),
                              hits, angle, offset))
    return dict(brightPixels=len(points), minBins=best[0], bins=best[1],
                hits=best[2], angle=best[3] if best[0] else None,
                offset=best[4] if best[0] else None)
