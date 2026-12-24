"""Offline local peak measurement for native 13 by 13 stamps."""
from math import fsum
from statistics import median

from tools.scientific_transients.peak_concentration import peak_fraction


def local_peak_fraction(stamp, valid, saturation):
    """Measure the central peak's share of its 3 by 3 positive excess."""
    if peak_fraction(stamp, valid, saturation) is None:
        return None
    sky = median(stamp[y][x] for y in range(13) for x in range(13)
                 if (y - 6)**2 + (x - 6)**2 >= 30)
    # Resolve exact ties by larger row, then larger column.
    peak, row, col = max((stamp[y][x], y, x)
                         for y in range(4, 9) for x in range(4, 9))
    if peak <= sky:
        return None
    total = fsum(max(0, stamp[y][x] - sky)
                 for y in range(row - 1, row + 2)
                 for x in range(col - 1, col + 2))
    return (peak - sky) / total
