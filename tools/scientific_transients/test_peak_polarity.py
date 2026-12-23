import math
import random
import unittest

from tools.scientific_transients.peak_polarity import Support, measure_polarity


def point(x, y=0):
    return {"position": [x, y], "score": 1}


class Polarity(unittest.TestCase):
    def test_wrap_and_ties(self):
        p = point(0)
        data = [point(359.9999), p, point(2), p]
        a, b = measure_polarity(1, 2, [p, p], data, [], 1)
        self.assertEqual((a.row, b.row), (1, 2))
        self.assertEqual(a.positive, Support(3, (2, 4), 0))
        self.assertEqual(b.positive, a.positive)
        self.assertEqual(a.negative, Support(0, (), None))

    def test_poles_and_signs(self):
        a, = measure_polarity(1, 2, [point(359, 90)], [], [point(1, 90)], 1)
        self.assertEqual(a.negative, Support(1, (1,), 0))
        self.assertEqual(a.positive.count, 0)

    def test_inclusive(self):
        a, = measure_polarity(1, 2, [point(0)], [point(1)], [point(1.001)], 3600)
        self.assertEqual((a.positive.count, a.negative.count), (1, 0))

    def test_input(self):
        p = point(1)
        for args in [(1, 1, [], [], [], 1), (True, 2, [], [], [], 1),
                     (1, 2, [], [], [], math.nan), (1, 2, [], [], [], -1),
                     (1, 2, [], [], [point(360)], 1),
                     (1, 2, [p]*1001, [p]*500, [p]*500, 1)]:
            with self.assertRaises(ValueError):
                measure_polarity(*args)

    def test_chord_oracle(self):
        rng = random.Random(20261223)

        def xyz(p):
            x, y = map(math.radians, p["position"])
            return math.cos(x)*math.cos(y), math.sin(x)*math.cos(y), math.sin(y)

        for _ in range(250):
            p = point(rng.uniform(1, 359), rng.uniform(-89, 89))
            x, y = p["position"]
            data = [point(x+rng.uniform(-.002, .002), y+rng.uniform(-.002, .002))
                    for _ in range(12)]
            a, = measure_polarity(3, 4, [p], data[:6], data[6:], 3)
            for report, cat in [(a.positive, data[:6]), (a.negative, data[6:])]:
                d = [7200*math.degrees(math.asin(math.dist(xyz(p), xyz(q))/2)) for q in cat]
                self.assertEqual(report.count, sum(v <= 3 for v in d))
                if report.count:
                    self.assertAlmostEqual(report.distance_arcsec, min(d), places=8)
                    self.assertEqual(report.nearest_rows, (d.index(min(d))+1,))
