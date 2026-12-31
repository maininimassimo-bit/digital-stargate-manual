import unittest

from .motion_refinement import refine

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, 'requires NumPy')
class MotionRefinementTests(unittest.TestCase):
    def setUp(self):
        y, x = np.indices((14, 16))
        self.images = []
        for f in (0, 0.375, 1):
            a, b = x - (8.25 - f*3.5), y - (4.125 + f*4.25)
            self.images.append(20 - a*a - 2*b*b + 0.5*a*b)

    def test_signed_shift_and_mixed_curvature(self):
        for dtype in (np.float32, np.float64):
            r = refine([a.astype(dtype) for a in self.images], 0.375, 8, 4, -3, 4)
            self.assertEqual(r.status, 'FITTED')
            np.testing.assert_allclose(r[:4], [8.25, 4.125, -3.5, 4.25], atol=1e-10, rtol=0)

    def test_fallback(self):
        for images, dx, status in (
                (self.images, -8, 'EDGE'), (self.images, -1, 'OUT_OF_RANGE'),
                ([-a for a in self.images], -3, 'UNSTABLE'),
                ([np.zeros_like(self.images[0])]*3, -3, 'UNSTABLE')):
            self.assertEqual(refine(images, 0.375, 8, 4, dx, 4), (8, 4, dx, 4, status))
        self.images[1][6, 7] = -np.inf
        self.assertEqual(refine(self.images, 0.375, 8, 4, -3, 4).status, 'MASKED')

    def test_nearly_flat_axis(self):
        y, x = np.indices((14, 16))
        ridge = -(x - 8)**2 - 1e-14 * (y - 4)**2
        self.assertEqual(refine([ridge]*3, 0.5, 8, 4, 0, 0).status, 'UNSTABLE')

    def test_invalid(self):
        for f in (True, 0., 1., float('nan')):
            with self.assertRaises(ValueError):
                refine(self.images, f, 8, 4, -3, 4)
        for img in (np.ma.array(self.images[0]), np.zeros((10, 10)), self.images[0].astype(int)):
            with self.assertRaises(ValueError):
                refine([img, *self.images[1:]], 0.375, 8, 4, -3, 4)
        with self.assertRaises(ValueError):
            refine(self.images, 0.375, 8, 4, True, 4)
        self.images[0][4, 8] = 1e200
        with self.assertRaises(ValueError):
            refine(self.images, 0.375, 8, 4, -3, 4)
