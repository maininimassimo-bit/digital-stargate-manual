import unittest

from tools.scientific_transients.aperture_support import common_aperture

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, 'requires NumPy')
class SupportTests(unittest.TestCase):
    def setUp(self):
        self.bad = np.zeros((3, 49, 49), bool)
        self.psf = np.zeros((3, 13, 13), bool)
        self.psf[:, 6, 6] = True

    def test_asymmetric_convolution(self):
        self.psf[0, 6, 4] = True
        self.psf[1, 7, 7] = True
        self.psf[2, 4, 6] = True
        for i in range(3):
            self.bad.fill(False)
            self.bad[i, 24, 34] = True
            expected = np.zeros((25, 25), bool)
            for a, b in np.argwhere(self.psf[(i+1) % 3]):
                for c, d in np.argwhere(self.psf[(i+2) % 3]):
                    expected[a+c, 10+b+d] = True
            weights, excluded = common_aperture(self.bad, self.psf)
            np.testing.assert_array_equal(excluded, expected)
            self.assertTrue((weights[excluded] == 0).all())

    def test_half_sky_and_gradient(self):
        y, x = np.indices((25, 25)) - 12
        sky = (x*x+y*y >= 81) & (x*x+y*y <= 144)
        rows, cols = np.where(sky)
        self.assertEqual(len(rows), 192)
        self.bad[1, rows[:96]+12, cols[:96]+12] = True
        weights, _ = common_aperture(self.bad, self.psf)
        signal = 20. + 2*x - 3*y
        signal[12, 12] += 57.
        self.assertAlmostEqual((weights*signal).sum(), 57.)
        self.bad[2, rows[96]+12, cols[96]+12] = True
        with self.assertRaises(ValueError):
            common_aperture(self.bad, self.psf)

    def test_core_contamination_after_two_filters(self):
        self.bad[0, 24, 39] = True
        self.psf[1:, 6, 1] = True
        with self.assertRaises(ValueError):
            common_aperture(self.bad, self.psf)

    def test_invalid_inputs(self):
        for bad in (self.bad[:2], self.bad.astype(int), np.ma.array(self.bad)):
            with self.assertRaises(ValueError):
                common_aperture(bad, self.psf)
        self.psf[2] = False
        with self.assertRaises(ValueError):
            common_aperture(self.bad, self.psf)
