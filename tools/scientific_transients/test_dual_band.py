import unittest

from .dual_band import rank_pair

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "requires NumPy")
class DualBandTests(unittest.TestCase):
    def setUp(self):
        self.g = np.random.default_rng(42).normal(size=(5, 24, 24))
        self.r = self.g.copy()

    def test_persistence_bands_and_masks(self):
        self.g[3:, 1, 3] = 100
        self.r[3, 1, 3] = 100
        a = rank_pair(self.g, self.r)
        self.assertEqual(len(a), 12)
        self.assertEqual(a[False, False, "g"]["peaks"][0][:2], (3, 1))
        self.assertFalse(a[False, False, "joint"]["peaks"])
        self.r[4, 1, 3] = 100
        self.assertTrue(rank_pair(self.g, self.r)[False, False, "joint"]["peaks"])
        self.r[2, 1, 3] = np.nan
        masked = rank_pair(self.g, self.r)[False, False, "joint"]
        self.assertEqual(masked, {"valid": 575, "peaks": []})

    def test_negative_control_ties_and_edges(self):
        self.g[:, 0, [0, 5, 6, 23]] = np.array([100, 0, 0, 0, 0])[:, None]
        a = rank_pair(self.g, self.g)
        peaks = a[True, True, "joint"]["peaks"]
        self.assertEqual([p[:2] for p in peaks], [(0, 0), (6, 0), (23, 0)])
        self.assertFalse(a[True, False, "joint"]["peaks"])

    def test_invalid_or_uninformative(self):
        masked = np.ma.array(self.g, mask=False)
        masked[3:, 1, 3] = np.ma.masked
        for bad in (masked, list(masked)):
            with self.assertRaises(ValueError):
                rank_pair(bad, self.r)
        for bad in (self.g[:4], self.g[:, :, :-1], self.g.astype(int),
                    np.zeros_like(self.g), np.full_like(self.g, np.nan),
                    np.full_like(self.g, np.inf)):
            with self.assertRaises(ValueError):
                rank_pair(self.g, bad)

    def test_disjoint_support(self):
        self.g[:, :12] = np.nan
        self.r[:, 12:] = np.nan
        a = rank_pair(self.g, self.r)
        self.assertEqual(a[False, False, "joint"], {"valid": 0, "peaks": []})
