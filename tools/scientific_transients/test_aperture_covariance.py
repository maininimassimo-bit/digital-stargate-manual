import unittest

from tools.scientific_transients.aperture_support import (
    aperture_covariance, aperture_operators, common_aperture, registered_triplet,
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

    def test_registered_shared_sources(self):
        rng = np.random.default_rng(42)
        exposures, perturbations = [], []
        for i in range(3):
            shape = (55+i, 58-i)
            image = rng.normal(size=shape)
            mask = np.zeros(shape, bool)
            variance = rng.uniform(.25, 4., size=shape)
            variance[15, 15] = np.nan
            coords = np.mgrid[3:52, 4:53].reshape(2, -1) + i*.27
            exposures.append((image, mask, variance, coords, np.eye(2)))
            perturbations.append(rng.normal(size=(image.size, 4)))
        shared = sparse.csr_matrix(np.vstack(perturbations))
        empty = sparse.csr_matrix((shared.shape[0], 0))
        baseline, independent, _ = registered_triplet(exposures, self.psf, shared_input=empty)
        sums, cov, _ = registered_triplet(exposures, self.psf, shared_input=shared)
        np.testing.assert_array_equal(sums, baseline)
        response = []
        for k in range(4):
            shifted = [(im + p[:, k].reshape(im.shape), *rest)
                       for (im, *rest), p in zip(exposures, perturbations)]
            change, _, _ = registered_triplet(shifted, self.psf, shared_input=empty)
            response.append(change - baseline)
        np.testing.assert_allclose(cov-independent, np.array(response).T @ response,
                                   atol=1e-9, rtol=1e-10)
        with self.assertRaises(ValueError):
            registered_triplet(exposures, self.psf, shared_input=shared[:-1])
        shared.data[0] = np.inf
        with self.assertRaises(ValueError):
            registered_triplet(exposures, self.psf, shared_input=shared)

    def test_registered_perfectly_shared(self):
        image = np.ones((55, 55))
        centers = np.mgrid[3:52, 3:52].reshape(2, -1)
        frame = image, image < 0, image, centers, np.eye(2)
        common = sparse.vstack([sparse.eye(image.size)]*3)
        sums, cov, excluded = registered_triplet([frame]*3, self.psf, shared_input=common)
        self.assertFalse(excluded.any())
        np.testing.assert_allclose(sums, 0, atol=1e-10)
        self.assertGreater(cov[0, 1], 0.)
        np.testing.assert_allclose(cov, (1+np.eye(3))*cov[0, 1])
