import unittest

from tools.scientific_transients.local_covariance import local_covariance, operator_covariance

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

    def test_epoch_operators(self):
        ops = np.stack([self.w, self.w[::-1], self.w[:, ::-1]])
        result = operator_covariance(self.p, ops)
        expected = local_covariance(self.p * (ops / self.w), self.w)
        for key in ('pixelDiagonal', 'lagOne', 'sample'):
            np.testing.assert_allclose(result[key], expected[key], atol=1e-10)
        with self.assertRaises(ValueError):
            local_covariance(self.p, ops)
        with self.assertRaises(ValueError):
            operator_covariance(self.p, self.w)
        ops[0] += 1
        ops[1] -= 1
        with self.assertRaises(ValueError):
            operator_covariance(self.p, ops)

    def test_asymmetric_psfs(self):
        try:
            from scipy.signal import convolve2d
        except ImportError:
            self.skipTest('requires SciPy')
        from tools.scientific_transients.aperture_support import aperture_operators, common_aperture
        rng = np.random.default_rng(814)
        p = rng.normal(size=(8, 3, 49, 49))
        psf = rng.uniform(size=(3, 13, 13))
        psf /= psf.sum(axis=(1, 2), keepdims=True)
        bad = np.zeros_like(p[0], dtype=bool)
        ops, _ = aperture_operators(bad, psf)
        w, _ = common_aperture(bad, psf > 0)
        matched = np.array([[convolve2d(convolve2d(row[i], psf[i-1], mode='valid'),
                                        psf[i-2], mode='valid') for i in range(3)] for row in p])
        before = operator_covariance(p, ops)
        after = local_covariance(matched, w)
        np.testing.assert_allclose(before['sample'], after['sample'], atol=1e-11)
        self.assertFalse(np.allclose(before['lagOne'], after['lagOne']))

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
