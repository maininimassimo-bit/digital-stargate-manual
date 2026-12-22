import random
import unittest
from statistics import correlation
from struct import pack

from tools.scientific_transients.adjacent_difference import adjacent_difference


def raw(xs):
    return pack(f"<{len(xs)}H", *xs)


class AdjacentTests(unittest.TestCase):
    def test_signed_extremes_no_wrap(self):
        a = raw([65535, 0, 65535, 0, 65535, 0])
        b = raw([0, 65535, 0, 65535, 0, 65535])
        x, y = adjacent_difference(a, b, 3, 2)
        self.assertEqual((x.pairs, y.pairs), (4, 3))
        self.assertEqual((x.correlation, y.correlation), (-1, -1))
        self.assertEqual(x.first, 16 * 65535**2)
        self.assertEqual((x, y), adjacent_difference(b, a, 3, 2))

    def test_undefined(self):
        a = raw([0, 1, 2])
        for shape in [(3, 1), (1, 3)]:
            for r in adjacent_difference(a, a, *shape):
                self.assertIsNone(r.correlation)
        x, y = adjacent_difference(a, raw([0, 0, 0]), 3, 1, (0, 0, 2, 1))
        self.assertEqual((x.pairs, y.pairs), (1, 0))
        self.assertIsNone(x.correlation)
        self.assertIsNone(y.correlation)

    def test_region_against_statistics(self):
        rng = random.Random(46351)
        a, b = [[rng.randrange(65536) for _ in range(77)] for _ in range(2)]
        d = [x - y for x, y in zip(a, b)]
        for x, y, w, h in [(0, 0, 11, 7), (3, 1, 8, 6), (0, 2, 4, 3)]:
            result = adjacent_difference(raw(a), raw(b), 11, 7, (x, y, w, h))
            for z, dx, dy in zip(result, (1, 0), (0, 1)):
                idx = [j * 11 + i for j in range(y, y + h - dy)
                       for i in range(x, x + w - dx)]
                self.assertEqual(z.pairs, len(idx))
                expected = correlation([d[i] for i in idx], [d[i + dx + 11 * dy] for i in idx])
                self.assertAlmostEqual(z.correlation, expected, places=14)

    def test_input_refusals(self):
        a = raw([1, 2, 3, 4])
        for args in [(bytearray(a), a, 2, 2), (a, a[:-1], 2, 2), (a, a, True, 4),
                     (a, a, 2, 2, (0, 0, True, 2)), (a, a, 2, 2, (1, 1, 2, 1)),
                     (a, a, 2, 2, (0, 0, 1, 1)), (a, a, 2, 2, (-1, 0, 2, 2))]:
            with self.assertRaises(ValueError):
                adjacent_difference(*args)
