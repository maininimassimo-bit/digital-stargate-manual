import unittest
from fractions import Fraction

from tools.scientific_transients.motion_six import predict_six


class TestSix(unittest.TestCase):
    def setUp(self):
        self.t = [0, 1, 3, 5, 6, 8, 10, 12, 14, 17]
        self.f = [[(str(i), (t-4)*10**6, -7)] for i, t in enumerate(self.t[:6])]

    def test_exact_and_irregular(self):
        for offset in (0, 1_700_000_000_000_000):
            track, = predict_six(self.f, [t+offset for t in self.t],
                                 high=8_000_000, tolerance=0)
            self.assertEqual(track.keys, tuple(map(str, range(6))))
            self.assertEqual(len(track.predictions), 4)
            for t, x, y in track.predictions:
                self.assertEqual(x, (t-offset-4)*10**6*track.denominator)
                self.assertEqual(y, -7*track.denominator)
        self.assertFalse(predict_six(self.f, self.t, low=8_000_001))

    def test_independent_rational_fit(self):
        self.f[1][0] = ('1', -3_000_000, 199)
        track, = predict_six(self.f, self.t)
        t = self.t[:6]
        y = [f[0][2] for f in self.f]
        mt, my = Fraction(sum(t), 6), Fraction(sum(y), 6)
        slope = (sum((u-mt)*(v-my) for u, v in zip(t, y)) /
                 sum((u-mt)**2 for u in t))
        for u, _, v in track.predictions:
            self.assertEqual(Fraction(v, track.denominator), my + slope*(u-mt))

    def test_ambiguity_and_missing(self):
        self.f[2].append(('other', -1_000_000, 1_999_993))
        self.assertFalse(predict_six(self.f, self.t))
        self.f[2].reverse()
        self.assertFalse(predict_six(self.f, self.t))
        self.f[2] = [('far', -1_000_000, 1_999_994)]
        self.assertFalse(predict_six(self.f, self.t))

    def test_invalid(self):
        for bad in (self.t[:6], self.t+[20], [True]+self.t[1:], [0]+self.t[:-1]):
            with self.assertRaises(ValueError):
                predict_six(self.f, bad)
        for kw in (dict(low=-1), dict(low=91_000_000), dict(tolerance=False),
                   dict(budget=0), dict(limit=0)):
            with self.assertRaises(ValueError):
                predict_six(self.f, self.t, **kw)
        self.f[4].append(self.f[0][0])
        with self.assertRaises(ValueError):
            predict_six(self.f, self.t)

    def test_residual_after_fit(self):
        for i, dy in enumerate((0, 2, -2, -2, -2, 0)):
            key, x, y = self.f[i][0]
            self.f[i][0] = (key, x, y+dy)
        self.assertFalse(predict_six(self.f, self.t, tolerance=2))

    def test_second_track_overflow(self):
        for frame in self.f:
            key, x, y = frame[0]
            frame.append((key+'b', x, y+100_000_000))
        tracks = predict_six(self.f, self.t, budget=10, limit=2)
        self.assertEqual(len(tracks), 2)
        with self.assertRaisesRegex(ValueError, "OUTPUT_NO_PARTIAL"):
            predict_six(self.f, self.t, limit=1)
        with self.assertRaisesRegex(ValueError, "BUDGET_NO_PARTIAL"):
            predict_six(self.f, self.t, budget=9)
        for frame in self.f:
            frame.reverse()
        self.assertEqual(predict_six(self.f, self.t), tracks)
