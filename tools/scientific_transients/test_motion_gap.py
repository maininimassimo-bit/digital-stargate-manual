import unittest

from tools.scientific_transients.motion_gap import supplement


class TestGap(unittest.TestCase):
    times = [i * 900_000_000 for i in range(5)]

    def frames(self, missing=1, step=6_000_000, y=0, prefix="a"):
        return [[(prefix+str(i), i*step if i != missing else -100_000_000, y, -1, 0)]
                for i in range(5)]

    def test_positions_and_speed_edges(self):
        for missing in range(4):
            for step in (4_500_000, 7_500_000, -6_000_000):
                self.assertEqual(supplement(self.frames(missing, step), self.times, []),
                                 [tuple((i, "a"+str(i)) for i in range(5) if i != missing)])
        for step in (4_499_999, 7_500_001):
            self.assertFalse(supplement(self.frames(step=step), self.times, []))

    def test_conflict_and_existing(self):
        frames = self.frames()
        for dy in (0, 2_000_000, 2_000_001):
            track = [(i*6_000_000, dy) for i in range(5)]
            self.assertEqual(bool(supplement(frames, self.times, [track])), dy > 2_000_000)
        for dy in (800_000, 1_800_000, 2_000_001):
            two = [a+b for a, b in zip(frames, self.frames(y=dy, prefix="b"))]
            self.assertEqual(len(supplement(two, self.times, [])), 2 if dy > 2_000_000 else 0)

    def test_shared_fifth(self):
        a = self.frames(y=-900_000)
        b = self.frames(y=900_000, prefix="b")
        frames = [x+y for x, y in zip(a, b)]
        frames[4] = [("one", 24_000_000, 0, 1, 0)]
        self.assertFalse(supplement(frames, self.times, []))

    def test_ambiguity_missing_and_orientation(self):
        for i in (2, 4):
            f = self.frames()
            f[i].append(("extra", i*6_000_000, 1_000_000, 1, 0))
            self.assertFalse(supplement(f, self.times, []))
        # A displaced detection can itself seed a different valid triple.
        # Use a transverse axis so it can only serve as a missing-epoch veto.
        for distance in (1_000_000, 1_000_001):
            f = self.frames()
            f[1].append(("extra", 6_000_000, distance, 0, 1))
            self.assertEqual(bool(supplement(f, self.times, [])), distance > 1_000_000)
        for i in (0, 2, 3, 4):
            f = self.frames()
            f[i][0] = (*f[i][0][:3], 0, 1)
            self.assertFalse(supplement(f, self.times, []))

    def test_invalid_inputs(self):
        for row in ([], [("a0", 1, 1, 1, 1)], [("x", 1, 1, 0, 0)], [("x", True, 1, 1, 1)]):
            f = self.frames()
            f[1] = row
            with self.assertRaises(ValueError):
                supplement(f, self.times, [])
        with self.assertRaisesRegex(ValueError, "TIMES"):
            supplement(self.frames(), self.times[::-1], [])
        with self.assertRaisesRegex(ValueError, "BUDGET_NO_PARTIAL"):
            supplement(self.frames(), self.times, [], budget=1)
        with self.assertRaisesRegex(ValueError, "TRACK"):
            supplement(self.frames(), self.times, [[]])
