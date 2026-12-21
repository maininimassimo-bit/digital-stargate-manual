"""Descriptive spatial decomposition of unmasked pairs of detector frames."""

from dataclasses import dataclass
from fractions import Fraction
from struct import iter_unpack


@dataclass(frozen=True)
class SpatialDispersion:
    """Fractions of centered sum of squares. Residual includes interactions."""

    row: Fraction
    column: Fraction
    residual: Fraction


def pair_spatial_dispersion(left, right, width, height):
    """Split the signed frame difference into additive row/column and residual shares.

    Inputs are aligned row-major little-endian uint16 payloads without headers.
    Every pixel is used. Constant differences have undefined shares. The residual
    cannot be interpreted as physical read noise. Memory overhead is O(width).
    """
    if any(type(n) is not int or n < 2 for n in (width, height)):
        raise ValueError("GEOMETRY")
    if any(type(b) is not bytes or len(b) != 2 * width * height for b in (left, right)):
        raise ValueError("PAYLOAD")
    columns = [0] * width
    total = squares = row_squares = 0
    a = iter_unpack("<H", left)
    b = iter_unpack("<H", right)
    for _ in range(height):
        row_sum = 0
        for x in range(width):
            delta = next(a)[0] - next(b)[0]
            row_sum += delta
            columns[x] += delta
            squares += delta * delta
        total += row_sum
        row_squares += row_sum * row_sum
    # Multiply all centered sums of squares by pixel count to stay integral.
    correction = total * total
    centered = width * height * squares - correction
    if not centered:
        raise ValueError("CONSTANT_DIFFERENCE")
    rows = height * row_squares - correction
    cols = width * sum(v * v for v in columns) - correction
    return SpatialDispersion(Fraction(rows, centered), Fraction(cols, centered),
                             Fraction(centered - rows - cols, centered))
