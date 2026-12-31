import unittest

from .raw_shape import screen

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "requires NumPy")
class ShapeTests(unittest.TestCase):
    def test_width_boundaries(self):
        for dtype in (np.float32, np.float64):
            low, high = dtype(1.4), dtype(5)
            widths = np.array([low, high, np.nextafter(low, dtype(0)),
                               np.nextafter(high, dtype(6))])
            self.assertEqual(screen(self.data, self.mask, widths),
                             ("REVIEW", (False, False, None, None)))

    def setUp(self):
        self.data = np.random.default_rng(42).normal(size=(4, 17, 17))
        self.mask = np.zeros_like(self.data, dtype=bool)
        self.width = np.full(4, 2.0)

    def test_vote_threshold_and_neighbors(self):
        self.data[:, 8, 8] = 100
        self.data[1:, 7, 8] = 60
        self.assertEqual(screen(self.data, self.mask, self.width),
                         ("NO_VETO", (True, False, False, False)))
        self.data[1, 7, 8] = 1
        self.assertEqual(screen(self.data, self.mask, self.width),
                         ("VETO", (True, True, False, False)))

    def test_missing_overrides_votes(self):
        self.data[:, 8, 8] = 100
        for bad in (0, 6, np.nan, np.inf):
            self.width[0] = bad
            self.assertEqual(screen(self.data, self.mask, self.width)[0], "REVIEW")
        self.width[0] = 2
        self.mask[0, 0, 0] = True
        self.data[1] = 0
        self.data[2, 8, 8] = np.nan
        self.assertEqual(screen(self.data, self.mask, self.width),
                         ("REVIEW", (None, None, None, True)))

    def test_invalid_input(self):
        for bad in (self.data[:3], np.ma.array(self.data), self.data.astype(int)):
            with self.assertRaises(ValueError):
                screen(bad, self.mask, self.width)
        with self.assertRaises(ValueError):
            screen(self.data, self.mask.astype(int), self.width)

    def test_gaussian_at_edge_of_search(self):
        y, x = np.mgrid[-8:9, -8:9]
        self.data += 100 * np.exp(-((x-3)**2 + (y+3)**2) / 2)
        self.assertEqual(screen(self.data.astype(np.float32), self.mask, self.width),
                         ("NO_VETO", (False,) * 4))
