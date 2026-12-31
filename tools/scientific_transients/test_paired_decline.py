import unittest

from .paired_decline import measure

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "requires NumPy")
class DeclineTests(unittest.TestCase):
    def setUp(self):
        self.maps = np.random.default_rng(11).normal(100, 1, (3, 10, 12))
        self.epochs = (1., 2., 4.)
        self.controls = ((0, 0), (3, 4), (5, 6), (7, 8))
        for x, y in self.controls:
            self.maps[:, y, x] = 100
        self.maps[:, 2, 11] = (120, 110, 90)

    def test_scale_and_order(self):
        self.maps[1] *= 2
        self.maps[2] *= 4
        self.maps[1, 9, 9] = np.nan
        before = self.maps.copy()
        rows = measure(self.maps, self.epochs, (11, 2), self.controls)["rows"]
        self.assertEqual(len(rows), 15)
        self.assertEqual([r["coverage"] for r in rows[:3]], [119, 119, 120])
        self.assertEqual(rows[2]["gains"], (1., 4.))
        for row in rows:
            self.assertGreater(row["score"], 0)
            self.assertAlmostEqual(row["flux"] - row["comparison"][0],
                                   {(0, 1): 10, (1, 2): 20, (0, 2): 30}[row["pair"]])
        np.testing.assert_array_equal(before, self.maps)

    def test_omission(self):
        self.maps[1, 0, 0] = 400
        self.maps[1, 4, 3] = 200
        rows = measure(self.maps, self.epochs, (11, 2), self.controls)["rows"]
        self.assertEqual([r["gains"][1] for r in rows[::3]], [1.5, 1., 1., 2., 2.])
        self.assertEqual([r["omitted"] for r in rows[::3]], [None, 0, 1, 2, 3])

    def test_invalid_inputs(self):
        for maps, times, point, controls in (
            (self.maps[:2], self.epochs, (1, 1), self.controls),
            (self.maps, (1., 2., 2.), (1, 1), self.controls),
            (self.maps, self.epochs, (0, 0), self.controls),
            (self.maps, self.epochs, (-1, 0), self.controls),
            (self.maps, self.epochs, (False, 1), self.controls),
            (self.maps, self.epochs, (1, 1), self.controls[:2]),
            (np.ones_like(self.maps), self.epochs, (1, 1), self.controls),
        ):
            with self.assertRaises(ValueError):
                measure(maps, times, point, controls)

    def test_bad_flux(self):
        for y, x, bad in [(2, 11, np.nan), (0, 0, np.nan), (4, 3, 0.), (9, 9, np.inf)]:
            data = self.maps.copy()
            data[1, y, x] = bad
            with self.assertRaises(ValueError):
                measure(data, self.epochs, (11, 2), self.controls)
