import unittest

from tools.scientific_transients.decam_support import native_rejection, decam_triplet

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, 'requires numpy')
class DetectorTests(unittest.TestCase):
    def test_union(self):
        image = np.array([[1., np.nan, np.inf, 1, 1, 1, 1, 1, 1, 1]])
        dq = np.array([[0, 0, 0, 5, 8, 0, 0, 0, 0, 0]], dtype='>i2')
        weight = np.array([[1., 1, 1, 1, 1, 0, -1, np.nan, np.inf, 1]])
        prior = np.zeros_like(image, dtype=bool)
        prior[0, -1] = True
        planes = tuple(a.reshape(2, 5) for a in (image, dq, weight, prior))
        copies = [a.copy() for a in planes]
        result = native_rejection(*planes)
        np.testing.assert_array_equal(result.reshape(1, 10), [[False] + [True]*9])
        result[:] = False
        for array, expected in zip(planes, copies):
            np.testing.assert_array_equal(array, expected)

    def test_refuse(self):
        a = np.ones((3, 4))
        for bad in (a, a.astype(bool), a.astype(int)[:1],
                    np.ma.array(a.astype(int)), np.arange(12)):
            with self.assertRaises(ValueError):
                native_rejection(a, bad, a, a > 0)

    def test_triplet(self):
        try:
            from scipy.sparse import csr_matrix
        except ImportError:
            self.skipTest('requires scipy')
        from tools.scientific_transients.aperture_support import registered_triplet

        im = np.arange(56*56, dtype=float).reshape(56, 56)
        wt = np.full_like(im, 27.)
        prior = np.zeros_like(im, dtype=bool)
        tail = (np.ones_like(im), np.mgrid[3:52, 3:52].reshape(2, -1), np.eye(2))
        psf = np.zeros((3, 13, 13))
        psf[:, 6, 6] = 1.
        shared = csr_matrix((3*im.size, 0))
        expected = registered_triplet([(im, prior, *tail)]*3, psf, shared_input=shared)
        tiles = [(im, np.zeros_like(im, dtype=int), wt.copy(), prior, *tail)
                 for _ in range(3)]
        actual = decam_triplet(tiles, psf, shared_input=shared)
        for a, b in zip(actual, expected):
            np.testing.assert_array_equal(a, b)
        # Same physical error source contributing to all three central pixels.
        factor = np.zeros_like(im)
        factor[27, 27] = 2.
        common = csr_matrix(np.tile(factor.ravel(), 3)[:, None])
        _, cov, _ = decam_triplet(tiles, psf, shared_input=common)
        np.testing.assert_allclose(cov - actual[1], np.full((3, 3), 4.))
        for i, index, value in ((0, 1, 5), (1, 2, 0.), (2, 2, -1.)):
            plane = tiles[i][index]
            old = plane[27, 27]
            plane[27, 27] = value
            with self.assertRaisesRegex(ValueError, 'insufficient common aperture'):
                decam_triplet(tiles, psf, shared_input=shared)
            plane[27, 27] = old
