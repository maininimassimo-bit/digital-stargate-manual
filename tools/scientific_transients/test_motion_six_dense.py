"""Equivalence and rejection tests for the dense offline index."""
import random
import unittest

from tools.scientific_transients.motion_six import predict_six
from tools.scientific_transients.motion_six_dense import predict_six_dense


class DenseTests(unittest.TestCase):
    def test_irregular_sampling(self):
        rng = random.Random(20261222)
        for _ in range(500):
            times = sorted(rng.sample(range(-100, 101), rng.randrange(7, 11)))
            frames = []
            for i, t in enumerate(times[:6]):
                frames.append([(str(i), -2*t, t)] + [
                    (f"{i}:{j}", rng.randint(-200, 200), rng.randint(-100, 100))
                    for j in range(7)])
            args = (frames, times, rng.randrange(20), rng.randrange(20, 500),
                    rng.randrange(25))
            self.assertEqual(predict_six(*args), predict_six_dense(*args))

    def test_exact_and_ambiguous(self):
        times = list(range(7))
        frames = [[(str(i), -3*i, 4*i)] for i in times[:6]]
        for tol in (0, 1):
            self.assertEqual(len(predict_six_dense(frames, times, 25, 25, tol)), 1)
        frames[1].append(("border", -3, 5))
        self.assertEqual(predict_six_dense(frames, times, 25, 25, 1), ())
        self.assertEqual(len(predict_six_dense(frames, times, 25, 25, 0)), 1)

    def test_fringe_is_not_a_second_hypothesis(self):
        # The second epoch predicts 4.8. The fringe point at 6 is outside
        # tolerance 1 but the reverse lookup at 15 reaches 12 after rounding.
        times = [0, 4, 5, 6, 8, 10, 11]
        frames = [[(str(i), x, 0)] for i, x in enumerate([0, 5, 6, 7, 10, 12])]
        frames[1].append(("fringe", 6, 0.0))
        with self.assertRaisesRegex(ValueError, "DETECTION"):
            predict_six_dense(frames, times, 12, 12, 1)
        frames[1][-1] = ("fringe", 6, 0)
        expected = predict_six(frames, times, 12, 12, 1)
        self.assertEqual(len(expected), 1)
        self.assertEqual(predict_six_dense(frames, times, 12, 12, 1), expected)

    def test_dense_displacement_with_fixed_budget(self):
        times = list(range(7))
        frames = [[(f"{i}:{j}", j*100 + 10*i, 0) for j in range(100)]
                  for i in times[:6]]
        frames[1] = frames[1][:10]
        args = frames, times, 50, 1000, 0
        expected = predict_six(*args)
        self.assertGreaterEqual(len(expected), 10)
        with self.assertRaisesRegex(ValueError, "BUDGET_NO_PARTIAL"):
            predict_six(*args, budget=2000)
        self.assertEqual(predict_six_dense(*args, budget=2000), expected)

    def test_limits(self):
        frames = [[(str(i), 0, 0)] for i in range(6)]
        times = list(range(7))
        self.assertEqual(len(predict_six_dense(frames, times, 0, 0, 0)), 1)
        for kw, error in [({"limit": 0}, "OUTPUT_NO_PARTIAL"),
                          ({"budget": 0}, "BUDGET_NO_PARTIAL"),
                          ({"budget": 4_000_001}, "BOUNDS")]:
            with self.assertRaisesRegex(ValueError, error):
                predict_six_dense(frames, times, 0, 0, 0, **kw)
        frames[4] = frames[0]
        with self.assertRaisesRegex(ValueError, "DETECTION"):
            predict_six_dense(frames, times, 0, 0, 0)
