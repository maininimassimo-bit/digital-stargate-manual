import math
import unittest

from .compact_shape import compact_margins, pooled_margins


def image(fn):
    return [[fn(x, y) for x in range(-4, 5)] for y in range(-4, 5)]


class CompactTests(unittest.TestCase):
    def test_plane(self):
        self.assertEqual(compact_margins(image(lambda x, y: 13+x-2*y), fwhm=2),
                         (0., 0., 0., 0.))

    def test_pixel_integrated(self):
        def axis(x):
            return (math.erf((x+.5)/math.sqrt(2))-math.erf((x-.5)/math.sqrt(2)))/2
        star = image(lambda x, y: axis(x)*axis(y))
        a = compact_margins(star, fwhm=2.355)
        self.assertGreater(min(a), 0)
        b = compact_margins(image(lambda x, y: 3*axis(x)*axis(y)+16-x+y), fwhm=2.355)
        for u, v in zip(a, b):
            self.assertAlmostEqual(9*u, v, places=11)

    def test_offset_moffat(self):
        width = 2.4
        scale = width/(2*math.sqrt(2**(1/3.5)-1))

        def surface(x, y):
            return sum((1+(math.hypot(x+i/5-.75, y+j/5+.5)/scale)**2)**-3.5
                       for i in range(-2, 3) for j in range(-2, 3))/25

        data = image(surface)
        a = compact_margins(data, fwhm=width)
        self.assertGreater(min(a), 0)
        self.assertAlmostEqual(a.compact90, a.narrow_star, places=11)
        b = compact_margins(list(zip(*data)), fwhm=width)
        for u, v in zip(a, b):
            self.assertAlmostEqual(u, v, places=11)

    def test_simple(self):
        for fn in (lambda x, y: x == y == 0, lambda x, y: abs(x)+abs(y) <= 1,
                   lambda x, y: 0 <= x <= 1 and -1 <= y <= 0):
            a = compact_margins(image(lambda x, y: int(fn(x, y))), fwhm=2)
            self.assertLess(max(a), 0)

    def test_width_sensitivity(self):
        for width in (.65, .9):
            def fn(x, y):
                if max(abs(x), abs(y)) > 1:
                    return 0
                return math.exp(-((x-.25)**2+(y+.5)**2)/(2*width**2))
            a = compact_margins(image(fn), fwhm=2)
            self.assertGreaterEqual(a.simple, a.compact65)
            self.assertGreaterEqual(a.compact65, a.compact90)
            self.assertGreaterEqual(a.narrow_star, a.compact90)
            self.assertLess(a.narrow_star, 0)
            if width == .9:
                self.assertGreater(a.compact65, a.compact90)

    def test_pool(self):
        a = (1, image(lambda x, y: x*x+y), 2)
        b = (2, image(lambda x, y: y*y-x), 3)
        expected = tuple(sum(pair) for pair in zip(
            compact_margins(a[1], fwhm=2), compact_margins(b[1], fwhm=3)))
        self.assertEqual(pooled_margins([a, b]), expected)
        self.assertEqual(pooled_margins([b, a]), expected)
        for bad in ([], [a], [a, a], [a, None], [a, (False, b[1], 3)], [a, (0, b[1], 3)]):
            with self.assertRaises(ValueError):
                pooled_margins(bad)

    def test_invalid(self):
        data = image(lambda x, y: 0)
        for width in (.99, 8.01, float('inf'), float('nan'), True, '2'):
            with self.assertRaises(ValueError):
                compact_margins(data, fwhm=width)
        for bad in (data[:-1], data+[[]], [None]+data[1:], [data[0][1:]]+data[1:]):
            with self.assertRaises(ValueError):
                compact_margins(bad, fwhm=2)
        for val in (True, None, float('nan'), -float('inf'), 10**400):
            data[0][0] = val
            with self.assertRaises(ValueError):
                compact_margins(data, fwhm=2)
