import unittest
from tools.scientific_transients.counts_warp import place_master

from tools.scientific_transients.counts_warp import decam_invalid, warp_counts, warp_decam_counts
from tools.scientific_transients.counts_warp import warp_counts_noise, difference_shared_calibration

try:
    import numpy as np
    import scipy.ndimage
except ImportError:
    np = None


@unittest.skipIf(np is None, "requires NumPy and SciPy")
class WarpTests(unittest.TestCase):
    def test_master_overlap(self):
        a = np.arange(30).reshape(5, 6)
        for offset in [(2, 1), (-1, -2), (-2, 3), (0, 0), (5, -5)]:
            expected = np.full((6, 8), np.nan)
            for y, x in np.ndindex(a.shape):
                j, i = y + offset[0], x + offset[1]
                if 0 <= j < 6 and 0 <= i < 8:
                    expected[j, i] = a[y, x]
            actual = place_master(a, expected.shape, origin_yx=offset)
            np.testing.assert_array_equal(actual, expected)

    def test_master_edge_rejected_in_difference(self):
        a = np.ones((16, 16))
        flat = place_master(a[:10, :10], a.shape, origin_yx=(3, 3))
        centers = np.array([[1., 3., 8., 13.], [8., 3., 8., 8.]])
        first = a, a < 0, a, centers, np.eye(2)
        second = 2*a, a < 0, a, centers, np.eye(2)
        diff, bad, factor = difference_shared_calibration(
            first, second, flat=flat, bias_variance=a, flat_variance=a)
        np.testing.assert_array_equal(bad, [True, True, False, True])
        np.testing.assert_allclose(diff, [0., 0., -1., 0.])
        self.assertEqual(factor[bad].nnz, 0)
        self.assertGreater(factor[~bad].nnz, 0)

    def test_master_invalid(self):
        a = np.ones((3, 4))
        for offset in [(3, 0), (0, -4), (True, 1), (np.bool_(True), 0),
                       (0, .1), (0,), None]:
            with self.assertRaises(ValueError):
                place_master(a, a.shape, origin_yx=offset)
        for invalid in [np.ma.array(a), a[0], a[:0], a.astype(complex)]:
            with self.assertRaises(ValueError):
                place_master(invalid, a.shape, origin_yx=(0, 0))

    def test_shared_factor(self):
        image = np.arange(36.).reshape(6, 6)
        flat = 1. + image / 50
        mask = image < 0
        def exposure(x, shift):
            return x, mask, flat, np.array([[2., 3.], [2., 3.]]) + shift, np.eye(2)
        def run(x, y, shift):
            return difference_shared_calibration(exposure(x, 0), exposure(y, shift),
                                                 flat=flat, bias_variance=4*flat, flat_variance=flat/100)
        delta, bad, factor = run(image, image, 0)
        self.assertFalse(bad.any())
        self.assertEqual(factor[:, 72:].nnz, 0)
        self.assertEqual(np.count_nonzero(delta), 0)
        self.assertGreater(factor.nnz, 0)
        other = image + 4
        delta, bad, factor = run(image, other, .25)
        for k, unit in enumerate(np.eye(36).reshape(36, 6, 6)):
            step = 1e-5
            for offset, db, df in [(72, 2*np.sqrt(flat)*unit, 0),
                                   (108, 0, np.sqrt(flat/100)*unit)]:
                def predict(h):
                    x, y = [(v*flat-h*db)/(flat+h*df) for v in (image, other)]
                    return (warp_counts(x, mask, exposure(x, 0)[3], np.eye(2))[0]
                            - warp_counts(y, mask, exposure(y, .25)[3], np.eye(2))[0])
                ref = (predict(step)-predict(-step))/(2*step)
                np.testing.assert_allclose(factor[:, offset+k].toarray().ravel(), ref, atol=1e-8)

    def test_shared_rejection(self):
        p = np.ones((6, 6))
        x = (p, p < 0, p, [[2., 4.], [2., 4.]], np.eye(2))
        def run(f, y=x):
            return difference_shared_calibration(x, y, flat=f, bias_variance=p, flat_variance=p)
        for value in (0, -1, np.nan, np.inf):
            f = p.copy()
            f[2, 2] = value
            delta, bad, factor = run(f)
            np.testing.assert_array_equal(bad, [True, False])
            self.assertEqual(factor[0].nnz, 0)
        for f in (p[1:], np.ma.array(p), p.astype(bool)):
            with self.assertRaises(ValueError):
                run(f)
        with self.assertRaises(ValueError):
            run(p, (*x[:3], [[2.], [2.]], x[-1]))

    def test_noise_factor_matches_each_impulse(self):
        centers = [[2., 2.2, 2.2, 0.], [2., 3., 3., 0.]]
        matrix = [[-1.25, .25], [0, 1.5]]
        image = np.arange(36).reshape(6, 6)
        mask = np.zeros_like(image, dtype=bool)
        var = 1. + image
        values, bad, factor = warp_counts_noise(image, mask, var, centers, matrix)
        np.testing.assert_array_equal(bad, [False, False, False, True])
        columns = [warp_counts(x.reshape(image.shape), mask, centers, matrix)[0]
                   for x in np.eye(image.size)]
        operator = np.array(columns).T
        np.testing.assert_allclose(values, operator @ image.ravel())
        np.testing.assert_allclose(factor.toarray(), operator*np.sqrt(var.ravel()), atol=1e-14)
        covariance = (factor @ factor.T).toarray()
        self.assertGreater(covariance[0, 1], 0)
        self.assertEqual(covariance[1, 2], covariance[2, 2])
        self.assertEqual(covariance[3, 3], 0)

    def test_noise_rejection(self):
        var = np.ones_like(self.im, dtype=float)
        args = ([[4], [4]], np.eye(2))
        for value in (0, -1, np.nan, np.inf):
            var[5, 5] = value
            counts, bad, factor = warp_counts_noise(self.im, self.mask, var, *args)
            self.assertTrue(bad[0])
            self.assertEqual(counts[0], 0)
            self.assertEqual(factor.nnz, 0)
        for value in (var.T, np.ma.array(var), self.mask):
            with self.assertRaises(ValueError):
                warp_counts_noise(self.im, self.mask, value, *args)

    def test_decam_quality(self):
        dq = np.array([[0, 1, 5, -1], [0, 0, 0, 0]], dtype='>i4')
        wt = np.array([[1, 2, 0, 1], [0, -1, np.nan, np.inf]], dtype='>f4')
        np.testing.assert_array_equal(decam_invalid(dq, wt),
                                      [[False, True, True, True], [True]*4])
        for a, b in [(dq.T, wt), (dq.astype(float), wt), (dq, wt.astype(complex)),
                     (np.ma.array(dq), wt), (dq, np.ma.array(wt)), (dq, 1)]:
            with self.assertRaises(ValueError):
                decam_invalid(a, b)

    def test_decam_support(self):
        dq = np.zeros_like(self.im, dtype=int)
        wt = np.ones_like(self.im, dtype=float)
        dq[4, 4] = 1
        wt[7, 7] = 0
        counts, bad = warp_decam_counts(self.im, dq, wt,
                                        [[4, 5, 6, 9], [4, 5, 6, 9]], np.eye(2))
        np.testing.assert_array_equal(bad, [True, True, True, False])
        np.testing.assert_allclose(counts, [0, 0, 0, 29])

    def setUp(self):
        y, x = np.indices((12, 14))
        self.im = 20 + 2*x - y
        self.mask = np.zeros_like(x, dtype=bool)

    def test_reflection_and_area(self):
        v, m = warp_counts(self.im, self.mask, [[3, 5], [5, 6]],
                           [[-1.25, .25], [0, 1.5]])
        np.testing.assert_allclose(v, np.array([27, 27])*1.875)
        self.assertFalse(m.any())

    def test_outer_stencil_and_nan(self):
        im = self.im.astype(float)
        im[3, 3] = np.nan
        self.mask[6, 6] = True
        v, m = warp_counts(im, self.mask, [[4, 7, 0, 9], [4, 7, 9, 9]], np.eye(2))
        np.testing.assert_array_equal(m, [True, True, True, False])
        np.testing.assert_allclose(v, [0, 0, 0, 29])

    def test_unit_impulse(self):
        y, x = np.indices(self.im.shape)
        v, m = warp_counts((self.im*0 + ((y == 5) & (x == 7))), self.mask,
                           [y.ravel()+.31, x.ravel()-.25], np.eye(2))
        self.assertAlmostEqual(v.sum(), 1.)
        self.assertTrue(m.any())

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            warp_counts(np.ma.masked_equal(self.im, 24), self.mask,
                        [[3], [4]], np.eye(2))
        for matrix in (np.zeros((2, 2)), np.eye(2)*3, [[1, np.inf], [0, 1]]):
            with self.assertRaises(ValueError):
                warp_counts(self.im, self.mask, [[3], [4]], matrix)
        with self.assertRaises(ValueError):
            warp_counts(self.im, self.mask.astype(int), [[3], [4]], np.eye(2))
