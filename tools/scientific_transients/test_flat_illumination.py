from fractions import Fraction
import random
from struct import pack
import unittest

from tools.scientific_transients.flat_illumination import illumination


def buf(values):
    return pack(f"<{len(values)}H", *values)


class FlatIllumination(unittest.TestCase):
    def test_constant_ratio(self):
        a = list(range(1, 17))
        r = illumination(buf([2*x+30 for x in a]), buf([x+19 for x in a]),
                         buf([30]*16), buf([19]*16), 4, 4)
        self.assertEqual(r.tiles, (Fraction(2, 3),)*16)
        self.assertEqual(r.global_contrast, Fraction(2, 3))
        self.assertEqual(r.spread, 0)

    def test_opposite_slopes(self):
        a = buf([95, 105, 115, 125]*4)
        b = buf([125, 115, 105, 95]*4)
        d = buf([10]*16)
        r = illumination(a, b, d, d, 4, 4)
        self.assertEqual(r.global_contrast, 0)
        self.assertEqual(r.spread, Fraction(3, 5))
        self.assertEqual(r.tiles[0], Fraction(-3, 10))
        self.assertEqual(illumination(b, a, d, d, 4, 4).tiles, tuple(-x for x in r.tiles))

    def test_subtile_cancellation(self):
        a = buf([110, 90]*32)
        b = buf([90, 110]*32)
        d = buf([10]*64)
        r = illumination(a, b, d, d, 8, 8)
        self.assertNotEqual(a, b)
        self.assertEqual(r.tiles, (0,)*16)
        self.assertEqual((r.global_contrast, r.spread), (0, 0))

    def test_uneven_tiles(self):
        rng = random.Random(20261223)
        for _ in range(100):
            w, h = rng.randrange(4, 26), rng.randrange(4, 26)
            planes = [[rng.randrange(100, 65000) if i < 2 else rng.randrange(1, 99)
                       for _ in range(w*h)] for i in range(4)]
            r = illumination(*map(buf, planes), w, h)

            def oracle(x, y, n):
                indices = [j*w+i for j in range((y*h+n-1)//n, ((y+1)*h+n-1)//n)
                           for i in range((x*w+n-1)//n, ((x+1)*w+n-1)//n)]
                a, b, c, d = [sum(p[i] for i in indices) for p in planes]
                return Fraction(a-c-b+d, a+b-c-d)*2

            self.assertEqual(r.global_contrast, oracle(0, 0, 1))
            self.assertEqual(r.tiles, tuple(oracle(x, y, 4) for y in range(4) for x in range(4)))
            self.assertEqual(r.spread, max(r.tiles)-min(r.tiles))

    def test_invalid(self):
        a = buf([9]*16)
        d = buf([2]*16)
        for bad in [buf([n]+[9]*15) for n in (0, 1, 2, 65535)] + [a[:-1], bytearray(a)]:
            with self.assertRaises(ValueError):
                illumination(a, bad, d, d, 4, 4)
        for w, h in [(4, False), (2, 8), (4., 4), (3000, 3000)]:
            with self.assertRaisesRegex(ValueError, "GEOMETRY"):
                illumination(a, a, d, d, w, h)
