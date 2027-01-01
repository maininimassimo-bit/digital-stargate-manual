import unittest
from fractions import Fraction

from .motion_competition import inspect_path


class CompetitionTests(unittest.TestCase):
    def setUp(self):
        self.times = [3, 5, 9, 15, 25]
        self.path = list('abcde')
        self.frames = [[(k, t*3, -t)] for t, k in zip(self.times, self.path)]

    def run_case(self):
        return inspect_path(self.frames, self.times, self.path)

    def test_exact_boundary_and_order(self):
        self.frames[2] += [('z', 27, 1999991), ('A', 1200027, 1599991),
                           ('x', 27, -2000010)]
        result = self.run_case()
        self.assertEqual(result[2].hits, ('A', 'c', 'z'))
        self.assertEqual(result[2].nearest_other_squared, 2000000**2*result[2].denominator_squared)
        self.assertIsNone(result[1].nearest_other_squared)
        self.frames[2].reverse()
        self.assertEqual(self.run_case(), result)

    def test_missing_is_never_filled(self):
        self.path[0] = None
        r = self.run_case()[0]
        self.assertEqual((r.selected, r.selected_squared, r.nearest_other_squared, r.hits),
                         (None, None, 0, ('a',)))

    def test_multiple_missing(self):
        self.frames.append([('f', 90, -30)])
        self.times.append(30)
        self.path = [None, 'b', 'c', None, 'e', 'f']
        result = self.run_case()
        for i in (0, 3):
            self.assertIsNone(result[i].selected_squared)
            self.assertEqual(result[i].nearest_other_squared, 0)
        for i in (1, 2, 4, 5):
            self.assertEqual(result[i].selected_squared, 0)

    def test_omitted_outlier(self):
        self.frames[-1] = [('e', 3000075, -25), ('f', 75, -25)]
        r = self.run_case()[-1]
        self.assertEqual(r.hits, ('f',))
        self.assertEqual(r.selected_squared, 3000000**2*r.denominator_squared)
        self.assertEqual(r.nearest_other_squared, 0)

    def test_fractional_fit(self):
        self.frames[0] = [('a', 10, -3)]
        r = self.run_case()[3]
        # Independent centered regression of the x offset at t=15.
        t = [3, 5, 9, 25]
        mean = Fraction(sum(t), 4)
        weight = Fraction(1, 4)+(3-mean)*(15-mean)/sum((v-mean)**2 for v in t)
        self.assertEqual(Fraction(r.selected_squared, r.denominator_squared), weight**2)

    def test_invalid_inputs(self):
        for frames, times, path in [
                (self.frames, self.times, list('bacde')),
                (self.frames, self.times, [None, None, 'c', 'd', 'e']),
                (self.frames, self.times, list('abcd')+[False]),
                (self.frames, self.times[:-1], self.path),
                (self.frames, [True, 5, 9, 15, 25], self.path),
                (self.frames, [3, 5, 5, 15, 25], self.path),
                (self.frames, self.times[::-1], self.path),
                ([[]]+self.frames[1:], self.times, self.path),
                ([[('a', 0, True)]]+self.frames[1:], self.times, self.path),
                (self.frames[:4]+[self.frames[0]], self.times, self.path),
                ([self.frames[0]*10001]+self.frames[1:], self.times, self.path)]:
            with self.assertRaises(ValueError):
                inspect_path(frames, times, path)
