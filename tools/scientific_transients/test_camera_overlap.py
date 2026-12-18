import unittest

from .camera_overlap import compare


class TestCameraOverlap(unittest.TestCase):
    def setUp(self):
        self.a = [(t, (359.999+t/3600) % 360, 0) for t in (0, 3, 6, 9)]
        self.b = [(t, (359.999+t/3600) % 360, 0) for t in (1, 4, 7, 10)]

    def test_wrap_and_symmetry(self):
        rows = compare(self.a, self.b)
        self.assertEqual(rows, compare(self.b, self.a))
        self.assertEqual([t for t, _ in rows], [1, 3, 4, 6, 7, 9])
        self.assertLess(max(v for _, v in rows), 1e-8)

    def test_shift(self):
        b = [(t, a, 1/3600) for t, a, d in self.b]
        for _, v in compare(self.a, b):
            self.assertAlmostEqual(v, 1, places=8)

    def test_poles(self):
        for _, v in compare([(t, 0, 90) for t in range(4)],
                            [(t, 180, 90) for t in range(4)]):
            self.assertLess(v, 1e-9)

    def test_abutting_or_disjoint(self):
        for offset in (9, 10):
            with self.assertRaisesRegex(ValueError, "OVERLAP"):
                compare(self.a, [(t+offset, a, d) for t, a, d in self.a])

    def test_invalid(self):
        for bad in (self.a[:3], self.a[::-1], self.a[:3]+[self.a[2]]):
            with self.assertRaises(ValueError):
                compare(self.a, bad)
        for row in [(True, 1, 0), (0, 360, 0), (0, 1, -91), (0, 180, 0),
                    (0, float("nan"), 0), (0, 0, float("inf"))]:
            with self.assertRaises(ValueError):
                compare([row]+self.a[1:], self.b)

