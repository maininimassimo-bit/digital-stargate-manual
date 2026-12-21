import unittest
from fractions import Fraction
from struct import pack

from tools.scientific_transients.pair_spatial_dispersion import (
    SpatialDispersion, pair_spatial_dispersion as split,
)


def raw(values):
    return pack(f"<{len(values)}H", *values)


class SpatialTests(unittest.TestCase):
    def test_pure_components(self):
        for values, expected in (
            ([1, 1, 1, 9, 9, 9], (1, 0, 0)),
            ([1, 7, 9, 1, 7, 9], (0, 1, 0)),
            ([1, 2, 3, 3, 2, 1], (0, 0, 1)),
        ):
            self.assertEqual(split(raw(values), bytes(12), 3, 2), SpatialDispersion(*expected))

    def test_direct_projection(self):
        a = [65535, 0, 254, 1, 3, 250, 130, 32767, 1, 12, 9, 0]
        b = [0, 65535, 256, 1, 4, 150, 1030, 0, 0, 100, 8, 2]
        diff = [u - v for u, v in zip(a, b)]
        mean = Fraction(sum(diff), 12)
        centered = [d - mean for d in diff]
        rows = [sum(centered[y:y + 4]) / 4 for y in range(0, 12, 4)]
        cols = [sum(centered[x::4]) / 3 for x in range(4)]
        residual = [v - rows[i // 4] - cols[i % 4] for i, v in enumerate(centered)]
        power = sum(v**2 for v in centered)
        expected = SpatialDispersion(4 * sum(v**2 for v in rows) / power,
                                     3 * sum(v**2 for v in cols) / power,
                                     sum(v**2 for v in residual) / power)
        self.assertEqual(split(raw(a), raw(b), 4, 3), expected)
        self.assertEqual(split(raw(b), raw(a), 4, 3), expected)

    def test_overflow(self):
        a = raw([65535, 0] * 65536)
        b = raw([0, 65535] * 65536)
        self.assertEqual(split(a, b, 256, 512), SpatialDispersion(0, 1, 0))

    def test_constant(self):
        for b in (bytes(8), bytes([255]) * 8):
            with self.assertRaisesRegex(ValueError, "CONSTANT_DIFFERENCE"):
                split(bytes(8), b, 2, 2)

    def test_geometry(self):
        for n in (True, 1, 0, -1, 2.0):
            with self.assertRaisesRegex(ValueError, "GEOMETRY"):
                split(bytes(8), bytes(8), 2, n)

    def test_payload(self):
        for b in (bytes(7), bytes(9), bytearray(8), None):
            with self.assertRaisesRegex(ValueError, "PAYLOAD"):
                split(b, bytes(8), 2, 2)
            with self.assertRaisesRegex(ValueError, "PAYLOAD"):
                split(bytes(8), b, 2, 2)
