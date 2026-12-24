from array import array
import random
import statistics
import unittest

from tools.scientific_transients.bias_bands import bias_bands


def plane(h, w, values):
    return memoryview(array("H", values)).cast("B").cast("H", (h, w))


class BiasBandsTests(unittest.TestCase):
    def test_exact_and_constant(self):
        a = plane(64, 96, [65535] * (32*96) + [0] * (32*96))
        b = plane(64, 96, [0] * (32*96) + [65535] * (32*96))
        result = bias_bands(a, b)
        self.assertEqual(result["rows"]["covariance"], 4*65535**2/3)
        self.assertEqual(result["rows"]["correlation"], 1)
        self.assertIsNone(result["columns"]["correlation"])
        self.assertEqual(result, bias_bands(b, a))

    def test_opposed(self):
        a = plane(6, 6, [0]*36)
        b = plane(6, 6, [y if x < 3 else 5-y for y in range(6) for x in range(6)])
        self.assertEqual(bias_bands(a, b, 2)["rows"]["correlation"], -1)

    def test_independent_pixel_oracle(self):
        rng = random.Random(20261224)
        for h, w, s in [(6, 10, 2), (12, 18, 3), (16, 20, 4), (8, 6, 1)]:
            for _ in range(25):
                a, b = [plane(h, w, (rng.randrange(65536) for _ in range(h*w)))
                        for _ in range(2)]
                result = bias_bands(a, b, s)
                d = [[a[y, x] - b[y, x] for x in range(w)] for y in range(h)]
                for key, grid in (("rows", d), ("columns", list(zip(*d)))):
                    k = len(grid[0]) // 2
                    x, y = [[statistics.mean(v for row in grid[i:i+s] for v in row[j:j+k])
                             for i in range(0, len(grid), s)] for j in (0, k)]
                    self.assertEqual(result[key]["count"], len(x))
                    self.assertAlmostEqual(result[key]["correlation"], statistics.correlation(x, y))
                    self.assertAlmostEqual(result[key]["covariance"] / 1e9,
                                           statistics.covariance(x, y) / 1e9, places=14)

    def test_bad_input(self):
        a = plane(6, 6, [0]*36)
        for other in (None, bytes(72), a[::2], plane(6, 8, [0]*48),
                      memoryview(bytes(36)).cast("B", (6, 6))):
            with self.assertRaises(ValueError):
                bias_bands(a, other, 2)
        for side in (True, 1.0, 0, -2, 3, 4):
            with self.assertRaises(ValueError):
                bias_bands(a, a, side)
