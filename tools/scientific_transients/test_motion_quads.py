import itertools
import random
import unittest
from fractions import Fraction

from tools.scientific_transients.motion_quads import search


def exhaustive(frames, times, low, high, tolerance):
    expected = []
    for rows in itertools.product(*frames):
        a, b = rows[0], rows[-1]
        if not low**2 <= sum((a[j]-b[j])**2 for j in (1, 2)) <= high**2:
            continue
        for k in (1, 2):
            weight = Fraction(times[k]-times[0], times[-1]-times[0])
            errors = [rows[k][j] - a[j] - weight*(b[j]-a[j]) for j in (1, 2)]
            if sum(e**2 for e in errors) > tolerance**2:
                break
        else:
            expected.append(tuple(row[0] for row in rows))
    return sorted(expected)


class MotionQuads(unittest.TestCase):
    def setUp(self):
        self.frames = [[('a', -3, -4)], [('b', -3, -4)], [('c', 3, 4)], [('d', 3, 4)]]
        self.times = [0, 1, 2, 3]

    def test_fraction_oracle(self):
        rng = random.Random(510804)
        for _ in range(200):
            times = sorted(rng.sample(range(1000), 4))
            frames = [[(f'{k}_{j}', rng.randrange(-9, 10), rng.randrange(-9, 10))
                       for j in range(rng.randint(1, 6))] for k in range(4)]
            low, high = sorted(rng.choices(range(26), k=2))
            args = (times, low, high, rng.randrange(18))
            expected = exhaustive(frames, *args)
            self.assertEqual(expected, search(frames, *args)['matches'])
            self.assertEqual(expected, search([v[::-1] for v in frames], *args)['matches'])

    def test_bounds_and_no_rounding(self):
        result = search(self.frames, self.times, 10, 10, 4)
        self.assertEqual(result['matches'], [('a', 'b', 'c', 'd')])
        self.assertFalse(result['scientificAcceptance'])
        self.assertFalse(result['externalSubmission'])
        for bounds in [(10, 10, 3), (0, 9, 4), (11, 12, 4)]:
            self.assertEqual(search(self.frames, self.times, *bounds)['matches'], [])

    def test_large_signed_values(self):
        n = 10**16
        times = [-n, -1, 0, n]
        frames = [[(str(i), t//2, 0)] for i, t in enumerate(times)]
        self.assertFalse(search(frames, times, n, n, 0)['matches'])
        self.assertEqual(len(search(frames, times, n, n, 1)['matches']), 1)

    def test_preserve_ambiguity_and_fail_closed(self):
        frames = [[(k, 0, 0)] for k in 'abcd']
        frames[1].append(('e', 0, 0))
        result = search(frames, self.times, 0, 0, 0)
        self.assertEqual(result['matches'], [('a','b','c','d'), ('a','e','c','d')])
        with self.assertRaisesRegex(ValueError, 'OUTPUT_NO_PARTIAL'):
            search(frames, self.times, 0, 0, 0, limit=1)
        with self.assertRaisesRegex(ValueError, 'BUDGET_NO_PARTIAL'):
            search(frames, self.times, 0, 0, 0, budget=result['tested']-1)

    def test_reject_invalid(self):
        for times in [[1,2,2,3], [0,1,2], [0,2,1,3], [False,1,2,3]]:
            with self.assertRaisesRegex(ValueError, 'TIMES'):
                search(self.frames, times, 0, 10, 4)
        for bad in [[], [('a',0,0)], [('e',0.0,0)], [('e',1)], [('',0,0)]]:
            with self.assertRaises(ValueError):
                search(self.frames[:3]+[bad], self.times, 0, 10, 4)
        for bounds in [(1,0,1), (0,10,-1), (True,10,1), (0,10**17,1)]:
            with self.assertRaisesRegex(ValueError, 'BOUNDS'):
                search(self.frames, self.times, *bounds)

