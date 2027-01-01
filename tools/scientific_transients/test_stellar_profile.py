import unittest

from .stellar_profile import fit_star

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "requires NumPy")
class StellarProfileTests(unittest.TestCase):
    def test_quadrature(self):
        # Independent pixel integral with Gauss-Legendre quadrature.
        nodes, weights = np.polynomial.legendre.leggauss(16)
        for radius, sigma in [(6, .95), (7, 1.8), (9, 2.), (12, 3.)]:
            x = np.arange(-radius, radius+1)[:, None] + nodes / 2

            def axis(pos):
                return np.exp(-.5*((x-pos)/sigma)**2) @ (weights / 2)

            image = .02 + .13*np.outer(axis(-.37), axis(.21))
            for dtype in (np.float32, np.float64):
                stamp = image.astype(dtype)
                stamp.setflags(write=False)
                first, second, stable = fit_star(stamp, atol=1e-4)
                self.assertTrue(stable)
                for fit in (first, second):
                    np.testing.assert_allclose(fit[:5], [.13, .02, .21, -.37, sigma],
                                               rtol=0, atol=2e-6)

    def test_no_peak(self):
        a = np.ones((13, 13))
        self.assertEqual(fit_star(a), (None, None, False))
        a[6, 6] = 0
        self.assertEqual(fit_star(a), (None, None, False))

    def test_invalid_inputs(self):
        a = np.ones((15, 15))
        for bad in (a.tolist(), a[:14], a[:14, :14], a[:9, :9], a[None],
                    a.astype(int), a.astype("f2"), np.ma.array(a), a*np.nan,
                    a*np.inf, np.ones((27, 27))):
            with self.assertRaises(ValueError):
                fit_star(bad)
        for tol in (True, 1., -1., float("nan")):
            with self.assertRaises(ValueError):
                fit_star(a, atol=tol)

    def test_overflow_is_not_agreement(self):
        a = np.full((13, 13), -1e308)
        a[6, 6] = 1e308
        self.assertEqual(fit_star(a), (None, None, False))
