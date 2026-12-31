import unittest

from .residual_shape import assess

try:
    import numpy as np
except ImportError:
    np = None


@unittest.skipIf(np is None, "requires NumPy")
class ResidualTests(unittest.TestCase):
    def setUp(self):
        y, x = np.mgrid[-9:10, -9:10]
        self.a = np.tile(((x + y) % 3 - 1).astype(float), (4, 1, 1))
        self.a[:, 7:12, 7:12] = 0
        self.a[:, 9, 9:11] = [60, 40]
        self.b = np.zeros_like(self.a)
        self.mask = np.zeros_like(self.a, dtype=bool)

    def test_vote_counts_and_input_integrity(self):
        for n in range(5):
            a = self.a.copy()
            a[n:, 8:11, 8:11] = 40
            before = a.copy()
            label, votes, _ = assess(a, self.b, self.mask)
            self.assertEqual(label, ("NO_VETO", "REVIEW", "REVIEW", "COMPACT", "COMPACT")[n])
            self.assertEqual(votes, (True,) * n + (False,) * (4 - n))
            np.testing.assert_array_equal(a, before)

    def test_contrast_boundary(self):
        for value, expected in ((59, "COMPACT"), (60, "REVIEW"), (61, "REVIEW")):
            self.b[:, 9, 9] = value
            self.assertEqual(assess(self.a + self.b, self.b, self.mask)[0], expected)

    def test_missing_data(self):
        self.mask[0, 0, 0] = True
        self.b[1, 9, 9] = np.nan
        self.a[2] = 0
        self.a[3, 9, 9] = np.inf
        self.assertEqual(assess(self.a, self.b, self.mask), ("REVIEW", (None,) * 4, (None,) * 4))

    def test_overflow(self):
        self.a[0, 9, 9] = np.finfo(float).max
        self.b[0, 9, 9] = -self.a[0, 9, 9]
        self.assertEqual(assess(self.a, self.b, self.mask)[1], (None, True, True, True))

    def test_invalid_inputs(self):
        for bad in (self.a[:3], self.a.tolist(), self.mask, self.a.astype(np.float16)):
            with self.assertRaises(ValueError):
                assess(bad, self.b, self.mask)
        with self.assertRaises(ValueError):
            assess(self.a, self.b, self.a)
