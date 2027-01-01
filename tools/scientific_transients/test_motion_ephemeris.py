import unittest

from .motion_ephemeris import compare_sky


class EphemerisTests(unittest.TestCase):
    times = (1, 2, 4, 8, 16)

    def series(self, key, point):
        return key, [(t, point) for t in self.times]

    def test_radius_and_one_miss(self):
        track = self.series('t', (0, 0))
        candidate = self.series('a', (2/3600, 0))
        row, = compare_sky(self.times, [track], [candidate])
        self.assertTrue(row.within_radius)
        self.assertAlmostEqual(row.residuals[0], 2)
        candidate[1][-1] = (16, (2.001/3600, 0))
        row, = compare_sky(self.times, [track], [candidate])
        self.assertFalse(row.within_radius)
        track[1][-1] = (16, None)
        row, = compare_sky(self.times, [track], [candidate])
        self.assertTrue(row.within_radius)
        self.assertIsNone(row.residuals[-1])

    def test_sky(self):
        for p, q, arcsec in [
                ((359.9999, 0), (0.0001, 0), .72),
                ((0, 0), (180, 0), 648000),
                ((10, 90), (200, 90), 0),
                ((10, -90), (10, 90), 648000),
                ((0, 60), (.001, 60), 1.8)]:
            row, = compare_sky(self.times, [self.series('t', p)], [self.series('c', q)])
            self.assertAlmostEqual(row.residuals[0], arcsec)

    def test_ambiguity(self):
        tracks = [self.series('y', (0, 0)), self.series('x', (.0005, 0))]
        bodies = [self.series('b', (.001, 0)), self.series('a', (0, 0))]
        rows = compare_sky(self.times, tracks, bodies)
        self.assertEqual(rows, compare_sky(self.times, tracks[::-1], bodies[::-1]))
        self.assertEqual([(r.track, r.candidate, r.multiple_candidates, r.shared_candidate)
                          for r in rows], [('x', 'a', True, True), ('x', 'b', True, False),
                                           ('y', 'a', False, True), ('y', 'b', False, False)])

    def test_reject_misalignment(self):
        track = self.series('t', (0, 0))
        for bad in ([], [track]*2, [('a', track[1][:-1])], [('a', track[1][::-1])],
                    [('a', [(True, (0, 0))] + track[1][1:])], [self.series('a', None)]):
            with self.assertRaises(ValueError):
                compare_sky(self.times, [track], bad)
        with self.assertRaises(ValueError):
            compare_sky(self.times, [self.series('x', None)], [track])
        with self.assertRaises(ValueError):
            compare_sky(self.times[::-1], [track], [track])
        with self.assertRaisesRegex(ValueError, 'BOUNDS'):
            compare_sky(self.times, [track]*500, [track]*500)

    def test_bad_positions(self):
        for p in [(360, 0), (-1, 0), (0, 91), (False, 1), (float('nan'), 0),
                  (2, float('inf')), (0,), [0, 0]]:
            with self.assertRaises(ValueError):
                compare_sky(self.times, [self.series('t', p)], [self.series('a', (0, 0))])
