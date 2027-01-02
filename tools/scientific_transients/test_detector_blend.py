import math
import unittest

from tools.scientific_transients.detector_blend import measure_blend


class BlendTest(unittest.TestCase):
    def setUp(self):
        self.mask = [[True] * 9 for _ in range(9)]
        self.tile = [[3 + x - 2*y for x in range(9)] for y in range(9)]

    def fit(self, target=(0, 0), neighbor=(1, 0), sigma=1):
        return measure_blend(self.tile, self.mask, target=target,
                             neighbor=neighbor, sigma=sigma)

    def test_signed_and_swapped(self):
        def integral(x):
            return sum(math.exp(-.5 * (x + (k + .5)/1000 - .5)**2)
                       for k in range(1000)) / (1000 * math.sqrt(2*math.pi))

        for y in range(9):
            for x in range(9):
                self.tile[y][x] += (17*integral(x-4.5)*integral(y-4)
                                    - 9*integral(x-4)*integral(y-3.5))
        a = self.fit((.5, 0), (0, -.5))
        b = self.fit((0, -.5), (.5, 0))
        self.assertAlmostEqual(a.target, 17, places=4)
        self.assertAlmostEqual(a.neighbor, -9, places=4)
        self.assertAlmostEqual(a.neighbor, b.target)
        self.assertAlmostEqual(a.inflation, b.inflation)
        self.assertGreater(a.inflation, 1)
        self.assertLess(a.single, a.target)

    def test_indistinguishable(self):
        for delta in (0, 1e-7):
            self.assertIsNone(self.fit(neighbor=(delta, 0)))

    def test_boundaries(self):
        for sigma in (.25, 4):
            self.assertAlmostEqual(self.fit((-.5,.5), (2,-2), sigma).target, 0)

    def test_invalid(self):
        for args in [((0, 1),), ((0,),), ((True, 0),), ((0, 0), (3, 0)),
                     ((0, 0), (1, 1), .2), ((0, 0), (1, 1), math.nan)]:
            with self.assertRaises(ValueError):
                self.fit(*args)
        self.tile[0][0] = math.inf
        with self.assertRaises(ValueError):
            self.fit()
        self.mask[0][0] = False
        self.assertIsNone(self.fit())
        self.mask[0][0] = 0
        with self.assertRaises(ValueError):
            self.fit()
        self.mask[0].pop()
        with self.assertRaises(ValueError):
            self.fit()
