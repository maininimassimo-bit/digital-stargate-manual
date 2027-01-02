import unittest

from tools.scientific_transients.stellar_moments import quadrupole, summarize

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "NumPy required")
class TestMoments(unittest.TestCase):
    def setUp(self):
        y, x = np.mgrid[-24:25, -24:25]
        self.mask = np.zeros_like(y, dtype=bool)
        self.image = 200 + np.random.default_rng(42).normal(size=y.shape)
        self.image += 900*np.exp(-x*x/32 - y*y/8)

    def test_rotation_and_photometry(self):
        q = np.array(quadrupole(self.image, self.mask))
        self.assertGreater(q[0], .5)
        np.testing.assert_allclose(quadrupole(np.rot90(self.image), self.mask), -q)
        np.testing.assert_allclose(quadrupole(self.image*2+10, self.mask), q)
        self.assertLessEqual(np.linalg.norm(q), 1)

    def test_reject(self):
        for v in (0, 65000, np.nan, np.inf):
            a = self.image.copy()
            a[0, 0] = v
            self.assertIsNone(quadrupole(a, self.mask))
        self.assertIsNone(quadrupole(np.ones_like(self.image), self.mask))
        self.mask[-1, -1] = True
        self.assertIsNone(quadrupole(self.image, self.mask))
        with self.assertRaises(ValueError):
            quadrupole(self.image, self.mask.astype(int))
        with self.assertRaises(ValueError):
            quadrupole(self.image[1:], self.mask)

    def test_axial(self):
        a = np.tile([0., .5], (10, 1))
        self.assertIsNone(summarize(a[:9]))
        self.assertEqual(summarize(a), dict(count=10, medianMagnitude=.5,
                                            coherence=1., angleDegrees=45.))
        a[::2] *= -1
        self.assertIsNone(summarize(a)['angleDegrees'])
        self.assertEqual(summarize(a)['coherence'], 0)
        self.assertIsNone(summarize(a*0)['coherence'])
        for bad in (a*np.nan, a[:, 1], np.ones_like(a)):
            with self.assertRaises(ValueError):
                summarize(bad)
