import unittest

from .line_support import bilateral_support


class LineTests(unittest.TestCase):
    def setUp(self):
        self.a = [[(i+j) % 3 for i in range(51)] for j in range(51)]
        self.mask = [[False]*51 for _ in range(51)]

    def score(self, center=(25, 25)):
        return bilateral_support(self.a, self.mask, center_xy=center)

    def test_core_and_one_side(self):
        self.a[25][25] = 10000
        self.assertEqual(self.score()['brightPixels'], 0)
        self.a[25][35:49] = [100]*14
        r = self.score()
        self.assertEqual(r['minBins'], 0)
        self.assertIsNone(r['angle'])

    def test_bilateral(self):
        for i in range(2, 49):
            self.a[i][25] = 100
        r = self.score((25.25, 25.25))
        self.assertGreaterEqual(r['minBins'], 6)
        self.assertLessEqual(abs(r['angle']-90), 4)
        self.assertEqual(r['hits'], r['brightPixels'])

    def test_incomplete(self):
        for value in (True, 0, None):
            self.mask[25][30] = value
            with self.assertRaises(ValueError):
                self.score()
        self.mask[25][30] = False
        self.a[40][25] = float('nan')
        with self.assertRaises(ValueError):
            self.score()

    def test_geometry_and_sky(self):
        for center in [(25, 26), (25, float('nan')), (False, 25)]:
            with self.assertRaises(ValueError):
                self.score(center)
        self.a = [[1]*51 for _ in range(51)]
        with self.assertRaises(ValueError):
            self.score()
        self.a.pop()
        with self.assertRaises(ValueError):
            self.score()
