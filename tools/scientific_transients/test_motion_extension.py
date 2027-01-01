import unittest

from .motion_extension import extend_night

M = 1_000_000


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        self.times = list(range(5))
        self.frames = [[(str(i), i*10*M, 0)] for i in self.times]

    def run_case(self, later, **kwargs):
        return extend_night(self.frames, self.times, later, 5, **kwargs)

    def test_inclusive_and_unmatched(self):
        hits = [('z', 52*M, 0), ('a', 50*M, -2*M), ('out', 52*M, 1)]
        row, = self.run_case(hits)
        self.assertEqual(row.matches, ('a', 'z'))
        self.assertEqual(row.shared_input, ())
        self.assertEqual(row.shared_matches, ())
        self.assertEqual(self.run_case(hits[::-1]), (row,))
        self.assertEqual(self.run_case(hits[2:])[0].matches, ())

    def test_shared_future(self):
        for i, frame in enumerate(self.frames):
            frame.append(('b'+str(i), (10-i)*10*M, 0))
        out = self.run_case([('common', 50*M, 0)])
        self.assertEqual(len(out), 2)
        for row in out:
            self.assertEqual(row.shared_input, ())
            self.assertEqual(row.shared_matches, ('common',))
        for frame in self.frames:
            frame.reverse()
        self.assertEqual(self.run_case([('common', 50*M, 0)]), out)

    def test_shared_origin(self):
        for i in range(1, 5):
            self.frames[i].append(('b'+str(i), 0, i*10*M))
        out = self.run_case([('x', 50*M, 0), ('y', 0, 50*M)])
        self.assertEqual([r.shared_input for r in out], [('0',), ('0',)])
        self.assertEqual({r.matches for r in out}, {('x',), ('y',)})

    def test_missing_and_irregular(self):
        t = [0, 3, 5, 8, 14, 17, 18, 19]
        for gap in range(8):
            frames = [[(str(i), i*M, -i*M)] for i in t]
            frames[gap] = [('noise', 1000*M, 0)]
            row, = extend_night(frames, t, [('x', 23*M, -23*M)], 23)
            self.assertNotIn(gap, row.track.epochs)
            self.assertEqual(row.matches, ('x',))

    def test_validate_even_without_tracks(self):
        for i in range(5):
            self.frames[i] = [(str(i), 0, 0)]
        self.assertEqual(self.run_case([('other', 0, 0)]), ())
        for bad in ([], [('2', 0, 0)], [('a', True, 0)], [('a', 1, 2)]*2):
            with self.assertRaises(ValueError):
                self.run_case(bad)
        for t in (4, -1, 5.0, True, 10**16+1):
            with self.assertRaises(ValueError):
                extend_night(self.frames, self.times, [('x', 0, 0)], t)

    def test_no_partial(self):
        with self.assertRaisesRegex(ValueError, 'OUTPUT_NO_PARTIAL'):
            self.run_case([(str(i), 50*M, 0) for i in range(20, 27)], limit=6)
        with self.assertRaisesRegex(ValueError, 'BUDGET_NO_PARTIAL'):
            self.run_case([(str(i), 50*M, 0) for i in range(20, 220)], budget=100)
