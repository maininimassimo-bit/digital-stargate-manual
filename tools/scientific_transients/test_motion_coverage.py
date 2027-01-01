import unittest

from .motion_coverage import inspect_trail

try:
    import numpy as np
    import scipy.ndimage
except ImportError:
    np = None


@unittest.skipIf(np is None, 'requires offline NumPy and SciPy')
class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.d = np.full((62, 75), 3.)
        self.mask = np.zeros(self.d.shape, dtype=bool)

    def check(self, *points):
        return inspect_trail(self.d, self.mask, points)

    def test_radius_border_and_empty(self):
        self.d[24, 24] = np.nextafter(2., 3.)
        self.assertEqual(self.check().status, 'NO_CENTER')
        self.d[23, 24] = self.d[38, 50] = self.d[24, 51] = 0.
        self.assertEqual(self.check().status, 'BORDER')
        self.d[37, 50] = 2.
        row = self.check()
        self.assertEqual(row.status, 'UNMATCHED')
        self.assertEqual((row.in_radius, row.interior, row.available), (4, 1, 1))
        self.assertEqual(self.check((50, 37)).status, 'SINGLE')

    def test_square_corner(self):
        self.d[24, 24] = 0.
        self.mask[12, 12] = True
        self.assertEqual(self.check().status, 'MASKED')
        self.d[24, 25] = 1.
        row = self.check((25, 24))
        self.assertEqual((row.interior, row.available), (2, 1))
        self.assertEqual(row.status, 'SINGLE')

    def test_all_hits(self):
        self.d[24, 24] = self.d[35, 44] = 1.
        row = self.check((44, 35), (24, 24), (25, 25))
        self.assertEqual(row.status, 'MULTIPLE')
        self.assertEqual(row.matches, ((24, 24), (44, 35)))

    def test_invalid_even_if_far(self):
        for catalog in (None, [(24, 24)]*2, [(23, 25)], [(True, 30)],
                        [(24., 25)], [(24,)], [(25, 38)], [(51, 24)]):
            with self.assertRaises(ValueError):
                inspect_trail(self.d, self.mask, catalog)
        self.mask[24, 24] = True
        with self.assertRaises(ValueError):
            self.check((24, 24))

    def test_bad_planes(self):
        for d, mask in ((self.d[:48], self.mask[:48]), (self.d, self.mask.T),
                        (self.d.astype('f4'), self.mask), (self.d, self.d)):
            with self.assertRaises(ValueError):
                inspect_trail(d, mask, [])
        for v in (np.nan, np.inf, -1.):
            self.d[0, 0] = v
            with self.assertRaises(ValueError):
                self.check()

    def test_direct_enumeration(self):
        rng = np.random.default_rng(818)
        for _ in range(50):
            self.d[:] = rng.uniform(0, 5, self.d.shape)
            self.mask[:] = rng.random(self.d.shape) < .002
            expected = sum(self.d[y, x] <= 2 and
                           not self.mask[y-12:y+13, x-12:x+13].any()
                           for y in range(24, 38) for x in range(24, 51))
            self.assertEqual(self.check().available, expected)
