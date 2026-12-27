import unittest

from tools.scientific_transients.aperture_support import (
    aperture_covariance, aperture_operators, common_aperture,
)

try:
    import numpy as np
    from scipy import sparse
    from scipy.signal import convolve2d
except ImportError:
    np = None


@unittest.skipIf(np is None, 'requires NumPy and SciPy')
class CovarianceTests(unittest.TestCase):
    def setUp(self):
        self.bad = np.zeros((3, 49, 49), bool)
        self.psf = np.zeros((3, 13, 13))
        self.psf[:, 6, 6] = 1.

    def test_direct_filters_and_shared_factor(self):
        rng = np.random.default_rng(42)
        self.bad[2, 20, 7:10] = True
        self.psf[:, 4:9, 4:9] = rng.random((3, 5, 5))
        self.psf /= self.psf.sum(axis=(1, 2), keepdims=True)
        operators, excluded = aperture_operators(self.bad, self.psf)
        weights, mask = common_aperture(self.bad, self.psf > 0)
        np.testing.assert_array_equal(mask, excluded)
        self.assertTrue(excluded.any())
        self.assertFalse(operators[self.bad].any())
        # Compare with independent forward filtering for each latent source.
        factors = rng.normal(size=(3, 49, 49, 9))
        reference = np.zeros((3, 9))
        for i in range(3):
            for col in range(9):
                plane = factors[i, :, :, col]
                for j in range(3):
                    if j != i:
                        plane = convolve2d(plane, self.psf[j], mode='valid')
                reference[i, col] = np.sum(plane * weights)
        joint = sparse.csr_matrix(factors.reshape(-1, 9))
        actual = aperture_covariance(operators, joint)
        np.testing.assert_allclose(actual, reference @ reference.T, atol=1e-10)

    def test_shared_cancels_independent_adds(self):
        ops, _ = aperture_operators(self.bad, self.psf)
        eye = sparse.eye(49*49, format='csr')
        shared = sparse.vstack([eye]*3)
        independent = sparse.eye(ops.size, format='csr')
        noise = sparse.hstack([independent, 2*shared])
        variance = (ops[0]**2).sum()
        cov = aperture_covariance(ops, noise)
        np.testing.assert_allclose(cov, variance*(np.eye(3)+4))
        contrast = np.array([1., -1., 0.])
        self.assertAlmostEqual(contrast @ cov @ contrast, 2*variance)

    def test_reject_invalid(self):
        ops, _ = aperture_operators(self.bad, self.psf)
        for value in (np.nan, -1., 0., 1.01):
            self.psf[0, 6, 6] = value
            with self.assertRaises(ValueError):
                aperture_operators(self.bad, self.psf)
        for factor in (sparse.eye(49*49), sparse.csr_matrix((ops.size, 0)),
                       sparse.csr_matrix(np.full((ops.size, 1), np.nan)),
                       np.ones((ops.size, 1))):
            with self.assertRaises(ValueError):
                aperture_covariance(ops, factor)
