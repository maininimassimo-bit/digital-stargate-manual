import math
import unittest

from tools.scientific_transients.flat_transfer import compare_flat_maps


def grid(fn):
    return [[fn(x, y) for x in range(-21, 22)] for y in range(-16, 17)]


class FlatTransferTests(unittest.TestCase):
    def setUp(self):
        self.a = grid(lambda x, y: 1 + .0002*(x*x + y*y))

    def test_exact_models(self):
        for i in range(3):
            b = grid(lambda x, y: 1.1*self.a[y+16][x+21] + (.08 if i else 0)
                     + (.001*x - .002*y if i == 2 else 0))
            result = compare_flat_maps(self.a, b)
            for item in result[i:]:
                self.assertLess(item.p95_percent, 1e-10)
            for item in result[:i]:
                self.assertGreater(item.median_percent, .01)

    def test_holdout_and_axes(self):
        b = grid(lambda x, y: self.a[y+16][x+21]*(1.1 if x < 0 and y < 0 else 1))
        result = compare_flat_maps(self.a, b)
        for item in result:
            self.assertAlmostEqual(item.quadrant_medians[0], 100/11)
        b[16] = [3]*43
        for row in b:
            row[21] = 4
        self.assertEqual(result, compare_flat_maps(self.a, b))

    def test_percentile_boundary(self):
        # 68 large errors confined to one held-out quadrant. The other
        # quadrants see these in training, so verify their smaller errors.
        b = [row[:] for row in self.a]
        for n in range(68):
            b[n//21][n%21] *= .5
        result = compare_flat_maps(self.a, b)
        for item in result:
            self.assertGreater(item.p95_percent, 85)
            self.assertLess(item.p95_percent, 100)

    def test_reject(self):
        extreme = grid(lambda x, y: self.a[y+16][x+21]*(2 if x < 0 and y < 0 else 1))
        with self.assertRaisesRegex(ValueError, 'INVALID_PREDICTION'):
            compare_flat_maps(self.a, extreme)
        for invalid in [[], self.a[:-1], [[1]*42]*33, grid(lambda x,y: 1),
                        grid(lambda x,y: 1+x*.001)]:
            with self.assertRaises(ValueError):
                compare_flat_maps(invalid, self.a)
        for invalid in (math.inf, math.nan, True, 0, '1', 10**400):
            b = [row[:] for row in self.a]
            b[-1][-1] = invalid
            with self.assertRaisesRegex(ValueError, 'NORMALIZED_TILE'):
                compare_flat_maps(self.a, b)
