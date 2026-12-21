import itertools
import random
import unittest
from fractions import Fraction

from tools.scientific_transients.motion_forecast import Forecast, associate, predict


def exhaustive(frames, times, low, high, tolerance, radius):
    ts = times[:3]
    mean = Fraction(sum(ts), 3)
    variance = sum((t-mean)**2 for t in ts)
    dt = Fraction(ts[1]-ts[0], ts[2]-ts[0])
    out = {}
    for triple in itertools.product(*frames[:3]):
        start, mid, end = triple
        shift = sum((end[i]-start[i])**2 for i in (1, 2))
        if not low**2 <= shift <= high**2:
            continue
        if sum((mid[i]-start[i]-dt*(end[i]-start[i]))**2 for i in (1, 2)) > tolerance**2:
            continue
        pos = []
        for axis in (1, 2):
            avg = Fraction(sum(p[axis] for p in triple), 3)
            slope = sum((t-mean)*(p[axis]-avg) for t, p in zip(ts, triple)) / variance
            pos.append(avg + (times[3]-mean)*slope)
        labels = [k for k, x, y in frames[3]
                  if (x-pos[0])**2 + (y-pos[1])**2 <= radius**2]
        out[tuple(p[0] for p in triple)] = (pos, tuple(sorted(labels)))
    return out


class TestForecast(unittest.TestCase):
    def setUp(self):
        self.frames = [[('a', -6, -8)], [('b', -3, -4)], [('c', 0, 0)]]
        self.times = [0, 1, 2, 3]

    def test_exact_boundaries_and_alternatives(self):
        result = predict(self.frames, self.times, 10, 10, 0)
        self.assertEqual(associate(result, [('e', 6, 8), ('d', 0, 0)], 5),
                         {('a', 'b', 'c'): ('d', 'e')})
        self.assertEqual(associate(result, [('e', 6, 8)], 4), {('a', 'b', 'c'): ()})
        self.assertEqual(associate(result, [('e', 3, 4)], 0), {('a', 'b', 'c'): ('e',)})
        self.assertFalse(predict(self.frames, self.times, 0, 9, 0))

    def test_exhaustive(self):
        rng = random.Random(20261221)
        for i in range(120):
            offset = 10**16-100 if i % 2 else 0
            frames = [[(str(j)+str(k), offset+rng.randrange(-9, 10), rng.randrange(-9, 10))
                       for k in range(4)] for j in range(4)]
            times = sorted(rng.sample(range(100), 4))
            bounds = (rng.randrange(5), rng.randrange(5, 24), rng.randrange(10))
            radius = rng.randrange(12)
            expected = exhaustive(frames, times, *bounds, radius)
            result = predict(frames[:3], times, *bounds)
            labels = associate(result, frames[3], radius)
            actual = {f.keys: ([Fraction(x, f.denominator) for x in (f.x, f.y)], labels[f.keys])
                      for f in result}
            self.assertEqual(expected, actual)
            self.assertEqual(result, predict([f[::-1] for f in frames[:3]], times, *bounds))

    def test_resource_limits(self):
        for opt in [dict(limit=0), dict(budget=0)]:
            with self.assertRaisesRegex(ValueError, 'NO_PARTIAL'):
                predict(self.frames, self.times, 0, 10, 1, **opt)
            fits = predict(self.frames, self.times, 0, 10, 1)
            with self.assertRaisesRegex(ValueError, 'NO_PARTIAL'):
                associate(fits, [('e', 3, 4)], 1, **opt)

    def test_invalid_inputs(self):
        for times in [[0, 1, 2, 2], [0, True, 2, 3], [0, 1, 2, 10**17]]:
            with self.assertRaises(ValueError):
                predict(self.frames, times, 0, 10, 1)
        for frame in [[], [('a', 1, 2)], [('z', 1.5, 3)], [('z', True, 1)]]:
            with self.assertRaises(ValueError):
                predict(self.frames[:2]+[frame], self.times, 0, 10, 1)
        with self.assertRaises(ValueError):
            associate((Forecast(('a', 'b', 'c'), 0, 0, 0),), [('e', 1, 1)], 1)
        with self.assertRaises(ValueError):
            associate(predict(self.frames, self.times, 0, 10, 1), [('a', 1, 1)], 1)


if __name__ == '__main__':
    unittest.main()

