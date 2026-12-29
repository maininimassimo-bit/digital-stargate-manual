import unittest

from tools.scientific_transients.local_covariance import local_covariance

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, 'requires NumPy')
class LocalTests(unittest.TestCase):
    def setUp(self):
        self.p = np.random.default_rng(42).normal(size=(19, 3, 4, 5))
        self.w = np.arange(20).reshape(4, 5) - 9.5

    def test_explicit_all_pairs(self):
        result = local_covariance(self.p, self.w)
        cov = np.cov((self.p * self.w).reshape(19, -1).T).reshape(3, 20, 3, 20)
        coords = np.indices(self.w.shape).reshape(2, -1)
        lag = abs(coords[:, :, None] - coords[:, None, :]).max(axis=0)
        for key, limit in [('pixelDiagonal', 0), ('lagOne', 1), ('sample', 4)]:
            expected = (cov * (lag <= limit)[None, :, None, :]).sum(axis=(1, 3))
            np.testing.assert_allclose(result[key], expected, atol=1e-10)
        self.assertEqual(result['scientificValidation'], 'NOT_VALIDATED')

    def test_shared_sky(self):
        self.p[:, 1] = self.p[:, 0]
        result = local_covariance(self.p, self.w)
        for key in ('pixelDiagonal', 'lagOne', 'sample'):
            np.testing.assert_allclose(result[key][0], result[key][1], atol=1e-10)

    def test_negative_truncation_not_clipped(self):
        a = np.zeros((2, 2, 2, 3))
        a[0, 0, 0] = [1, 1, 1]
        result = local_covariance(a, [[1, -2, 1], [0, 0, 0]])
        self.assertLess(result['lagOneMinEigenvalue'], 0)
        self.assertEqual(result['sample'][0, 0], 0)

    def test_incomplete(self):
        for p in (self.p[:1], self.p[:, :1], self.p[:, :, :, :-1],
                  np.ma.array(self.p), self.p.astype(bool), self.p * np.nan):
            with self.assertRaises(ValueError):
                local_covariance(p, self.w)
        for w in (self.w + 1, self.w * 0, self.w * np.nan):
            with self.assertRaises(ValueError):
                local_covariance(self.p, w)
