import math
import unittest

from tools.scientific_transients.motion_stack import sample


TIMES = [60_000_000 * i for i in (0, 1, 3, 5, 6)]


class MotionStackTests(unittest.TestCase):
    def test_motion_sign_and_irregular_cadence(self):
        def pixel(k, x, y):
            return 10 * x + y + k

        value = sample(pixel, 10, 10, TIMES, 4, 4, 0.5, -0.25)
        self.assertEqual(value.samples, (29.75, 35.5, 46, 56.5, 62.25))
        self.assertEqual(value.mean, 46)
        self.assertEqual(value.without_max, 41.9375)

    def test_corner_and_tied_max(self):
        calls = []

        def pixel(k, x, y):
            calls.append((x, y))
            return [-5, -1, 9, 9, 1][k]

        result = sample(pixel, 4, 3, TIMES, 3, 2, 0, 0)
        self.assertEqual(calls, [(3, 2)] * 5)
        self.assertEqual(result.without_max, 1)

    def test_interpolation(self):
        result = sample(lambda k, x, y: x * y, 4, 4, TIMES, 1.25, 2.5, 0, 0)
        self.assertEqual(result.mean, 3.125)

    def test_missing_support(self):
        def pixel(k, x, y):
            return None if (k, x, y) == (4, 2, 2) else 1

        self.assertIsNone(sample(pixel, 3, 3, TIMES, 1.1, 1.1, 0, 0))
        self.assertIsNone(sample(pixel, 3, 3, TIMES, 1, 1, -0.5, 0))
        self.assertEqual(sample(pixel, 3, 3, TIMES, 1, 1, 0, 0).mean, 1)

    def test_invalid_inputs(self):
        for v in [math.inf, math.nan, True, 10**400, "1"]:
            with self.assertRaises(ValueError):
                sample(lambda *args: v, 3, 3, TIMES, 1, 1, 0, 0)
            with self.assertRaises(ValueError):
                sample(lambda *args: 1, 3, 3, TIMES, 1, 1, 0, v)
        for times in [TIMES[::-1], TIMES[:4], [1, 2, 3, 3, 5], [False, 1, 2, 3, 4]]:
            with self.assertRaises(ValueError):
                sample(lambda *args: 1, 3, 3, times, 1, 1, 0, 0)

    def test_large_outlier_does_not_cancel_other_terms(self):
        result = sample(lambda k, x, y: 1e80 if k == 1 else 2, 1, 1, TIMES, 0, 0, 0, 0)
        self.assertEqual(result.without_max, 2)
