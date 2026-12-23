import math
import unittest
from fractions import Fraction

from tools.scientific_transients.cluster_sensitivity import layouts, upper_zero


class SensitivityTests(unittest.TestCase):
    def test_endpoints(self):
        for sizes in ((59,), (1,) * 59, (20, 20, 19)):
            self.assertAlmostEqual(upper_zero(sizes, 0), 1 - .05 ** (1 / 59))
            self.assertAlmostEqual(upper_zero(sizes, 1), 1 - .05 ** (1 / len(sizes)))

    def test_exact_probability(self):
        for sizes in ((59,), (1,) * 59, (12, 8, 39)):
            last = 0
            for k in (1, 3, 9, 99, 999):
                bound = upper_zero(sizes, 1 / (k + 1))
                p = Fraction(bound)
                probability = math.prod((k * (1 - p) + j) / (k + j)
                                        for n in sizes for j in range(n))
                self.assertAlmostEqual(float(probability), .05, places=12)
                if last:
                    self.assertLessEqual(bound, last)
                last = bound

    def test_extremes(self):
        caps = (4, 25, 40)
        low, high = layouts(caps)
        self.assertEqual(low, (30, 25, 4))
        self.assertEqual(high, (40, 19))
        for x in range(5):
            for y in range(26):
                z = 59 - x - y
                if z <= 40:
                    v = upper_zero(tuple(filter(None, (x, y, z))), .3)
                    self.assertLessEqual(upper_zero(low, .3), v)
                    self.assertLessEqual(v, upper_zero(high, .3))

    def test_invalid(self):
        for caps in ((), (58,), (0, 59), (True, 59), (59.0,), (4097,), [59]):
            with self.assertRaises(ValueError):
                layouts(caps)
        for rho in (-.1, 1.1, math.nan, True, '0'):
            with self.assertRaises(ValueError):
                upper_zero((59,), rho)
        with self.assertRaises(ValueError):
            upper_zero((60,), .2)
