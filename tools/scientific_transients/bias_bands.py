"""Descriptive spatial covariance for aligned bias frames. No frame selection."""
from math import sqrt


def _report(first, second, pixels):
    n = len(first)

    def product(x, y):
        return n * sum(a * b for a, b in zip(x, y)) - sum(x) * sum(y)

    xy = product(first, second)
    norm2 = product(first, first) * product(second, second)
    return {
        "count": n,
        "covariance": xy / (n * (n - 1) * pixels**2),
        "correlation": xy / sqrt(norm2) if norm2 else None,
    }


def bias_bands(left, right, side=16):
    """Compare corresponding band means on opposite halves of a difference.

    Inputs are stable two-dimensional C-contiguous native uint16 buffers.
    Use separate matched exposures in the same orientation and ADU scale.
    """
    if type(side) is not int or side < 1:
        raise ValueError("BAND_WIDTH")
    try:
        planes = memoryview(left), memoryview(right)
    except TypeError as exc:
        raise ValueError("UINT16_PLANE") from exc
    for plane in planes:
        if (plane.ndim != 2 or plane.format not in ("H", "@H")
                or plane.itemsize != 2 or not plane.c_contiguous):
            raise ValueError("UINT16_PLANE")
    height, width = planes[0].shape
    if (planes[1].shape != (height, width)
            or any(n % 2 or n % side or n // side < 3 for n in (height, width))):
        raise ValueError("BAND_GEOMETRY")
    a, b = (p.cast("B").cast("H") for p in planes)
    rows = [[0] * (height // side) for _ in range(2)]
    cols = [[0] * (width // side) for _ in range(2)]
    # A band may straddle the vertical midline. Split it before accumulating.
    spans = []
    for x in range(0, width, side):
        end = x + side
        while x < end:
            stop = min(end, width // 2) if x < width // 2 else end
            spans.append((x, stop, x // side, int(x >= width // 2)))
            x = stop
    for y in range(height):
        offset = y * width
        half = cols[int(y >= height // 2)]
        band = y // side
        for start, stop, col, h in spans:
            part = slice(offset + start, offset + stop)
            delta = sum(a[part]) - sum(b[part])
            rows[h][band] += delta
            half[col] += delta
    return {
        "rows": _report(*rows, side * (width // 2)),
        "columns": _report(*cols, side * (height // 2)),
    }
