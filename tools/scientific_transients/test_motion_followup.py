import unittest

from .motion_followup import followup


class FollowupTests(unittest.TestCase):
    def setUp(self):
        self.center = (100., 0.)
        self.pred = [(i*1000000, (100+i*5/3600, 0.)) for i in range(8)]
        self.frames = [(t, [(str(i), p)]) for i, (t, p) in enumerate(self.pred)]

    def run_field(self):
        return followup(self.frames, 6, self.center, [('a', self.pred)])

    def test_missing(self):
        for i in [0, 3, 5]:
            self.setUp()
            for j in [i, 6]:
                self.frames[j][1][0] = ('off'+str(j), (100., .1))
            out = self.run_field()
            path, = out.detections
            self.assertEqual(path, tuple(None if k in [i, 6] else str(k) for k in range(8)))
            pair, = out.comparisons
            self.assertTrue(pair.within_radius)
            self.assertEqual(pair.track, '1' if i == 0 else '0')
            self.assertEqual(pair.residuals.count(None), 2)

    def test_duplicate_later_key(self):
        self.frames[-1][1].append(('6', self.center))
        with self.assertRaisesRegex(ValueError, 'KEY'):
            self.run_field()

    def test_initial_agreement_without_recovery(self):
        for i in [6, 7]:
            self.frames[i][1][0] = (str(i), (100., .1))
        out = self.run_field()
        self.assertTrue(out.comparisons[0].within_radius)
        support, = out.forward
        self.assertEqual((support.later_epochs, support.measured, support.within_radius),
                         (2, 0, 0))

    def test_forward_counts_per_candidate(self):
        other = self.pred.copy()
        other[7] = (7000000, self.center)
        out = followup(self.frames, 6, self.center, [('b', other), ('a', self.pred)])
        self.assertEqual([(x.track, x.candidate, x.measured, x.within_radius)
                          for x in out.forward], [('0', 'a', 2, 2), ('0', 'b', 2, 1)])

    def test_epoch(self):
        self.pred.reverse()
        with self.assertRaisesRegex(ValueError, 'EPOCH'):
            self.run_field()

    def test_time(self):
        self.frames[-2:] = self.frames[-2:][::-1]
        with self.assertRaisesRegex(ValueError, 'TIME'):
            self.run_field()

    def test_conflict(self):
        for i in [2, 7]:
            self.setUp()
            self.frames[i][1].append(('alt', self.pred[i][1]))
            with self.assertRaisesRegex(ValueError, 'AMBIGUOUS_FIELD'):
                self.run_field()

    def test_shared_future(self):
        for i in range(6):
            self.frames[i][1].append(('b'+str(i), (self.pred[i][1][0], (7-i)*6/3600)))
        with self.assertRaisesRegex(ValueError, 'AMBIGUOUS_FIELD'):
            self.run_field()

    def test_field(self):
        self.center = (0., 0.)
        with self.assertRaisesRegex(ValueError, 'FIELD'):
            self.run_field()

    def test_ephemerides_do_not_select(self):
        out = followup(self.frames, 6, self.center, [('a', self.pred), ('b', self.pred)])
        self.assertEqual(out.detections, self.run_field().detections)
        self.assertEqual(len(out.comparisons), 2)
        self.assertTrue(all(x.multiple_candidates for x in out.comparisons))
