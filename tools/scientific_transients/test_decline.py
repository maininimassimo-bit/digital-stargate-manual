import unittest

from .decline import rank_decline

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "requires NumPy")
class DeclineTests(unittest.TestCase):
    def setUp(self):
        self.a = np.random.default_rng(42).normal(100, 1, (5, 25, 30))
        self.pts = [(i, 0) for i in range(10)]
        self.a[3:, 12, 14] = [400, 200]

    def test_scale_and_order(self):
        a = self.a
        before = a.copy()
        result = rank_decline(a, a.astype("f4"), self.pts)
        self.assertEqual(result["ranking"][0][1:], (12, 14))
        self.assertEqual(result, rank_decline(a * 2, a.astype("f4"), self.pts))
        np.testing.assert_array_equal(before, a)
        for values in ([200, 400], [400, 1]):
            b = a.copy()
            b[3:, 12, 14] = values
            self.assertNotIn((12, 14), [v[1:] for v in rank_decline(a, b, self.pts)["ranking"]])

    def test_mask_and_controls(self):
        a = self.a
        a[0, 8, 10] = np.nan
        a[2, 0, 0] = 0
        result = rank_decline(a, a, self.pts)
        self.assertEqual(result["common"], 749)
        self.assertEqual(result["controls"], self.pts[1:])
        self.assertNotIn((12, 14), [v[1:] for v in result["ranking"]])
        a[4, 0, 1] = np.nan
        with self.assertRaises(ValueError):
            rank_decline(a, a, self.pts)

    def test_ties_and_edge(self):
        a = self.a
        a[:, 12, 15] = a[:, 12, 14]
        a[:, 3, 5] = a[:, 12, 14]
        ranked = rank_decline(a, a, self.pts)["ranking"]
        self.assertEqual([v[1:] for v in ranked[:2]], [(12, 15), (12, 14)])

    def test_rejections(self):
        a = self.a
        for pt in [(0, 0), (False, 1), (-1, 0), (1, 25)]:
            with self.assertRaises(ValueError):
                rank_decline(a, a, self.pts + [pt])
        for bad in [a[:4], a[:, :, :20], a.astype(int), np.ones_like(a),
                    np.full_like(a, np.inf), np.ma.array(a)]:
            with self.assertRaises(ValueError):
                rank_decline(a, bad, self.pts)
