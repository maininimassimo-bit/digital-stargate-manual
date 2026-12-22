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


class TestAssociations(unittest.TestCase):
    def setUp(self):
        from tools.scientific_transients.motion_six import Track
        self.track = Track(tuple("abcdef"), 2, ((7, -3, 0), (8, 0, 0), (9, 3, 0)))
        self.future = [(7, [('z', -1, 0), ('g', -2, 0), ('h', -3, 0)]),
                       (8, [('i', 2, 0)]), (9, [('j', 1, 0)])]

    def test_fractional_ambiguity_absence_and_single(self):
        from tools.scientific_transients.motion_six import associate_six
        got = associate_six((self.track,), self.future, radius=1)
        self.assertEqual(got, {self.track.keys: (('g', 'z'), (), ('j',))})
        self.assertEqual(associate_six((self.track,), self.future, radius=0),
                         {self.track.keys: ((), (), ())})

    def test_bounds_and_order(self):
        from tools.scientific_transients.motion_six import associate_six
        from dataclasses import replace
        for kwargs in (dict(limit=2), dict(budget=1), dict(radius=False)):
            with self.assertRaises(ValueError):
                associate_six((self.track,), self.future, **kwargs)
        for frames in ([], self.future[:2], self.future[::-1],
                       self.future[:2]+[(10, [('x', 1, 2)])],
                       self.future[:2]+[(9, [])]):
            with self.assertRaises(ValueError):
                associate_six((self.track,), frames)
        for tracks in ((self.track, self.track), (replace(self.track, denominator=0),),
                       (replace(self.track, predictions=((7, True, 0),)*3),)):
            with self.assertRaises(ValueError):
                associate_six(tracks, self.future)

    def test_key_reuse_even_outside_radius(self):
        from tools.scientific_transients.motion_six import associate_six
        for k in ('a', 'g'):
            with self.assertRaises(ValueError):
                associate_six((self.track,), self.future[:2]+[(9, [(k, 0, 100)])])

    def test_shared_detection(self):
        from tools.scientific_transients.motion_six import associate_six
        from dataclasses import replace
        second = replace(self.track, keys=tuple("abcdeX"))
        got = associate_six((self.track, second), self.future, radius=1)
        self.assertEqual(got[self.track.keys], got[second.keys])
        self.assertEqual(len(got), 2)


class TestDetectorMotion(unittest.TestCase):
    def setUp(self):
        self.rows = [(str(i), 'chip-A', 2, 3) for i in range(10)]

    def test_motion(self):
        from tools.scientific_transients.motion_six import detector_motion
        self.assertEqual(detector_motion(self.rows[:6]), (0, 0))
        self.rows[1] = ('1', 'chip-A', 5, 7)
        self.rows[6] = ('6', 'chip-A', 1, 0)
        self.assertEqual(detector_motion(self.rows), (25, 65))

    def test_refusals(self):
        from tools.scientific_transients.motion_six import detector_motion
        for row in [('6', 'chip-A', 2, 3), ('0', 'chip-B', 2, 3),
                    ('0', 'chip-A', True, 3), ('0', 'chip-A', 1, -1),
                    ('0', '', 2, 3), ('0', 'chip-A', 2**31, 3), ()]:
            with self.assertRaises(ValueError):
                detector_motion([row] + self.rows[1:])
        for rows in [self.rows[:5], self.rows + [('10', 'chip-A', 2, 3)]]:
            with self.assertRaises(ValueError):
                detector_motion(rows)
