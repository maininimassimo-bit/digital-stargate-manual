import unittest

from .motion_night import link_night


class NightTests(unittest.TestCase):
    def setUp(self):
        self.times = [0, 1, 3, 5, 6]
        self.frames = [[(str(i), (t-4)*5_000_000, -7)] for i, t in enumerate(self.times)]

    def full(self):
        return [r for r in link_night(self.frames, self.times) if len(r.keys) == 5]

    def test_exact_and_omissions(self):
        for n in range(5, 9):
            times = [10**16 - n*n + i*i for i in range(n)]
            frames = [[(str(i), i*i*1_000_000, -10**16)] for i in range(n)]
            rows = link_night(frames, times)
            self.assertEqual(len(rows), n+1)
            self.assertEqual([r.epochs for r in rows if r.maximal], [tuple(range(n))])

    def test_subset_rechecks_its_own_displacement(self):
        times = [1, 3, 6, 11, 20]
        frames = [[(str(i), t*650_000, 0)] for i, t in enumerate(times)]
        rows = link_night(frames, times)
        self.assertEqual(len(rows), 5)
        self.assertNotIn((0, 1, 2, 3), [row.epochs for row in rows])

    def test_unique_and_ambiguous_intermediate(self):
        self.frames[2].append(('other', -5_000_000, 1_999_994))
        self.assertEqual(len(self.full()), 1)
        self.frames[2][-1] = ('other', -5_000_000, 1_999_993)
        self.assertFalse(self.full())
        self.assertIn((0, 1, 3, 4), [r.epochs for r in link_night(self.frames, self.times)
                                      if r.maximal])

    def test_missing_end_or_middle(self):
        for i in range(5):
            frames = self.frames.copy()
            frames[i] = [('unrelated', 200_000_000, 0)]
            row, = link_night(frames, self.times)
            self.assertTrue(row.maximal)
            self.assertEqual(row.epochs, tuple(k for k in range(5) if k != i))

    def test_displacement_boundaries(self):
        for d in (7_999_999, 8_000_000, 90_000_000, 90_000_001):
            self.frames = [[(str(i), t*d//6, 0)] for i, t in enumerate(self.times)]
            self.assertEqual(bool(self.full()), 8_000_000 <= d <= 90_000_000)

    def test_errors_not_partial_results(self):
        for kwargs in (dict(limit=1), dict(budget=1)):
            with self.assertRaisesRegex(ValueError, 'NO_PARTIAL'):
                link_night(self.frames, self.times, **kwargs)
        for times in ([0, 1, 1, 2, 3], [0, True, 2, 3, 4], self.times[:-1]):
            with self.assertRaises(ValueError):
                link_night(self.frames, times)
        for bad in ([], [('0', 2, 3)], [('k', 0., 4)]):
            with self.assertRaises(ValueError):
                link_night(self.frames[:-1] + [bad], self.times)
