import unittest

from .coverage_fallback import supplement
from .dual_band import rank_pair

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "requires NumPy")
class CoverageTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(42)
        self.g, self.r = rng.normal(size=(2, 5, 32, 32))
        self.a, self.b = rng.normal(size=(2, 2, 32, 32))

    def test_primary_priority_and_provenance(self):
        g, r, a, b = self.g, self.r, self.a, self.b
        for x, value in [(0, 60), (3, 900), (8, 120), (22, -100)]:
            g[3:, 0, x] = r[3:, 0, x] = value
            a[:, 0, x] = b[:, 0, x] = value
        g[3, 0, [3, 8, 22]] = np.nan
        r[4, 0, 8] = np.nan
        primary, extra = supplement(g, r, a, b)
        self.assertEqual(primary, rank_pair(g, r))
        self.assertEqual(extra[False]["additional_valid"], 3)
        self.assertEqual(extra[False]["searchable"], 2)
        self.assertEqual([(x, y, flags) for x, y, _, flags in extra[False]["peaks"]],
                         [(8, 0, (True, False, False, True))])
        self.assertEqual(extra[True]["peaks"][0][3], (True, False, False, False))

    def test_no_override_or_reference_repair(self):
        self.a[:, 2, 2] = self.b[:, 2, 2] = 900
        self.g[1, 5, 5] = np.nan
        _, extra = supplement(self.g, self.r, self.a, self.b)
        self.assertEqual(extra[False]["additional_valid"], 0)

    def test_touching_disks_keep_both_primary_neighbors(self):
        for x in (0, 6, 12):
            self.g[3:, 1, x] = self.r[3:, 1, x] = 100
        self.g[3, 1, 6] = np.nan
        self.a[0, 1, 6] = 200
        original, extra = supplement(self.g, self.r, self.a, self.b)
        self.assertEqual(len(original[False, False, "joint"]["peaks"]), 2)
        self.assertFalse(extra[False]["peaks"])
        (candidate, neighbors), = extra[False]["review"]
        self.assertEqual(candidate[:2], (6, 1))
        self.assertEqual(candidate[3], (True, False, False, False))
        self.assertEqual(neighbors, ((0, 1), (12, 1)))

    def test_negative_supplement_boundary(self):
        for y, value in [(0, -200), (6, -100), (13, -80)]:
            self.g[3:, y, 0] = self.r[3:, y, 0] = value
            self.r[4, y, 0] = np.nan
            self.b[1, y, 0] = value
        _, extra = supplement(self.g, self.r, self.a, self.b)
        self.assertEqual([p[:2] for p in extra[True]["peaks"]], [(0, 0), (0, 13)])
        self.assertEqual(extra[True]["review"][0][1], ((0, 0),))

    def test_ambiguous_peak_cannot_hide_weaker_neighbor(self):
        for x, value in [(0, 60), (6, 200), (7, 80)]:
            self.g[3:, 1, x] = self.r[3:, 1, x] = value
            self.a[0, 1, x] = value
        self.g[3, 1, 6:8] = np.nan
        _, extra = supplement(self.g, self.r, self.a, self.b)
        self.assertEqual(extra[False]["review"][0][0][:2], (6, 1))
        self.assertEqual(extra[False]["peaks"][0][:2], (7, 1))

    def test_invalid_alternate(self):
        for bad in (self.a[:1], self.a.astype(int), None, self.a * np.inf,
                    np.full_like(self.a, np.nan)):
            with self.assertRaises(ValueError):
                supplement(self.g, self.r, self.a, bad)
