import unittest
from fractions import Fraction
from statistics import variance
from struct import pack

from tools.scientific_transients.pair_moments import pair_moments


def raw(*values):
    return pack("<" + "H" * len(values), *values)


class PairTests(unittest.TestCase):
    def test_signed_extremes(self):
        a, b, d = pair_moments(raw(0, 65535), raw(65535, 0), 2, 1)
        self.assertEqual(a, b)
        self.assertEqual(a.sample_variance, Fraction(1, 2))
        self.assertEqual((d.minimum, d.maximum, d.mean, d.sample_variance),
                         (-65535, 65535, 0, 2))

    def test_pedestal_and_endian(self):
        data = bytes.fromhex("fe ff ff ff")
        a, _, d = pair_moments(data, data, 1, 2)
        self.assertEqual(a.total, 131069)
        self.assertEqual(a.sample_variance, Fraction(1, 2*65535**2))
        self.assertEqual(d.sample_variance, 0)

    def test_stride_and_axis_order(self):
        a = raw(9, 1, 5, 17, 7, 3)
        b = raw(0, 4, 8, 0, 2, 6)
        for moments, values in zip(pair_moments(a, b, 3, 2, (1, 0, 2, 2)),
                                   [(1, 5, 7, 3), (4, 8, 2, 6), (-3, -3, 5, -3)]):
            self.assertEqual(moments.samples, 4)
            self.assertEqual(moments.mean, Fraction(sum(values), 4*65535))
            self.assertEqual(moments.sample_variance, variance(Fraction(v, 65535) for v in values))

    def test_negative_constant(self):
        d = pair_moments(raw(0, 0), raw(65535, 65535), 2, 1)[2]
        self.assertEqual((d.maximum, d.minimum, d.mean, d.sample_variance), (-65535, -65535, -1, 0))

    def test_dimensions(self):
        for w, h in [(0, 2), (1, 1), (2, True), (2, 1.0), (100001, 1), (2752, 2161)]:
            with self.assertRaisesRegex(ValueError, "GEOMETRY"):
                pair_moments(b"", b"", w, h)

    def test_payload(self):
        for invalid in [raw(2), raw(2, 3, 4), bytearray(4), None]:
            with self.assertRaisesRegex(ValueError, "PAYLOAD"):
                pair_moments(raw(1, 2), invalid, 1, 2)

    def test_regions(self):
        b = raw(1, 2, 3, 4)
        for r in [(0, 0, 1, 1), (-1, 0, 2, 2), (0, 1, 2, 2), (1, 0, 2, 1),
                  (0, 0, 0, 2), (0, 0, 2, True), (0, 0), [0, 0, 2, 2]]:
            with self.assertRaisesRegex(ValueError, "REGION"):
                pair_moments(b, b, 2, 2, r)
