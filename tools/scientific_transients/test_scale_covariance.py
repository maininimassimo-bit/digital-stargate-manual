import itertools
import unittest

from tools.scientific_transients.scale_covariance import scale_moments

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, 'requires NumPy')
class ScaleTests(unittest.TestCase):
    def test_ordered_draws(self):
        for n in (3, 4, 5, 6):
            a = np.arange(n) / 10
            data = np.column_stack((a, -a, np.round(a, 0), a * a))
            r = scale_moments(data)
            draws = np.array(list(itertools.product(range(n), repeat=n)))
            mag = np.median(data[draws], axis=1)
            factors = np.exp(-np.log(10) * mag / 2.5)
            v = np.column_stack((mag, factors))
            self.assertEqual(len(v), r['orderedDraws'])
            np.testing.assert_allclose(r['bias'] + r['point'], v.mean(0), atol=1e-12)
            np.testing.assert_allclose(r['covariance'], np.cov(v.T, ddof=0), atol=1e-12)
            self.assertEqual(r['scientificValidation'], 'NOT_VALIDATED')

    def test_constant_and_shared_columns(self):
        r = scale_moments([[2.5, 0, 0], [2.5, 1, 1], [2.5, -1, -1]])
        self.assertAlmostEqual(r['point'][3], .1)
        self.assertEqual(r['covariance'][3, 3], 0.)
        np.testing.assert_array_equal(r['covariance'][4], r['covariance'][5])
        self.assertLess(r['covariance'][1, 4], 0)

    def test_missing_or_unbounded(self):
        for invalid in (np.zeros((2, 1)), np.zeros((12, 1)), np.zeros((3, 16)),
                        np.zeros((3, 0)), np.zeros((3, 1), dtype=bool),
                        np.ma.array(np.ones((3, 1))), [[1], [2], [np.nan]],
                        [[1], [2], [np.inf]], [[-1000], [1], [3]]):
            with self.assertRaises((ValueError, FloatingPointError)):
                scale_moments(invalid)
