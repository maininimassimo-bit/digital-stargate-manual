import unittest

from tools.scientific_transients.motion_fifth import associate


class TestFifth(unittest.TestCase):
    times = [i * 900_000_000 for i in range(5)]

    def track(self, name="a", dx=2_000_000, y=0):
        return [(name + str(i), i * dx, y) for i in range(4)]

    def test_radius_and_step_inclusive(self):
        for x in (7_000_000, 9_000_000):
            self.assertEqual(associate([self.track()], self.times, [("z", x, 0)]),
                             [("a0", "a1", "a2", "a3", "z")])
        self.assertFalse(associate([self.track()], self.times, [("z", 9_000_001, 0)]))

    def test_irregular_clock_and_negative_velocity(self):
        times = [0, 1, 3, 5, 8]
        track = [(str(i), -i * 2_000_000, i * 1_000_000) for i in times[:4]]
        clock = [10**15 + t * 900_000_000 for t in times]
        self.assertTrue(associate([track], clock, [("z", -16_000_000, 8_000_000)]))

    def test_step_and_speed(self):
        slow = self.track(dx=750_000)
        self.assertFalse(associate([slow], self.times, [("z", 2_300_000, 0)]))
        for dx in (749_999, 750_000, 7_500_000, 7_500_001):
            self.assertEqual(bool(associate([self.track(dx=dx)], self.times, [("z", dx*4, 0)])),
                             dx in (750_000, 7_500_000))

    def test_ambiguity_and_budget(self):
        tracks = [self.track(), self.track("b", y=1_000_000)]
        fifth = [("x", 8_000_000, 500_000), ("y", 8_000_000, -900_000)]
        self.assertFalse(associate(tracks, self.times, fifth))
        self.assertFalse(associate(tracks, self.times, fifth[:1]))
        with self.assertRaisesRegex(ValueError, "BUDGET_NO_PARTIAL"):
            associate(tracks, self.times, fifth, budget=1)

    def test_bad_input(self):
        for clock in (self.times[:4], [0, 1, 2, 2, 4], [False, 1, 2, 3, 4]):
            with self.assertRaises(ValueError):
                associate([], clock, [("z", 0, 0)])
        for fifth in ([], [("a1", 0, 0)], [("z", True, 0)]):
            with self.assertRaises(ValueError):
                associate([self.track()], self.times, fifth)

    def test_residual_inclusive(self):
        for delta in (650_000, 650_001):
            track = [(name, x, sign * delta) for (name, x, _), sign
                     in zip(self.track(), (1, -1, -1, 1))]
            self.assertEqual(bool(associate([track], self.times, [("z", 8_000_000, 0)])),
                             delta == 650_000)
