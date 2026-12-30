import itertools
import unittest

from tools.scientific_transients.motion_groups import TrackGroup, group_tracks


def track(x):
    return tuple((x, i) for i in range(5))


class MotionGroupsTest(unittest.TestCase):
    def test_chain_preserves_ambiguity(self):
        rows = [('z', track(0)), ('b', track(1)), ('a', track(1.5))]
        for order in itertools.permutations(rows):
            groups = group_tracks(order)
            self.assertEqual(groups, (
                TrackGroup('z', ('z', 'b'), ('a',)),
                TrackGroup('a', ('a',), ('b',)),
            ))
            self.assertTrue(all(g.needs_review for g in groups))

    def test_crossing(self):
        a = track(0)
        groups = group_tracks([('a', a), ('b', a[::-1])])
        self.assertEqual(len(groups), 2)
        self.assertFalse(any(g.needs_review for g in groups))

    def test_medoid_and_duplicate_coordinates(self):
        rows = [('a', track(0)), ('b', track(.2)), ('c', track(.9))]
        self.assertEqual(group_tracks(rows)[0].representative, 'b')
        group, = group_tracks([('z', track(0)), ('a', track(0))])
        self.assertEqual(group.members, ('a', 'z'))
        self.assertTrue(group.needs_review)

    def test_invalid_input(self):
        good = ('x', track(1))
        for bad in [None, [None], [good, good], [('', track(1))],
                    [('x', ())], [good] * 513]:
            with self.assertRaises(ValueError):
                group_tracks(bad)
        for val in [True, float('nan'), float('inf'), 10**400, '1']:
            with self.assertRaises(ValueError):
                group_tracks([good, ('y', track(val))])
        self.assertEqual(group_tracks([]), ())

    def test_boundary(self):
        groups = group_tracks([(str(i), track(i * 2)) for i in range(512)])
        self.assertEqual(len(groups), 512)
