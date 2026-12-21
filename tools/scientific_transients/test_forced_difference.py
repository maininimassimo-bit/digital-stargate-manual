import math
import random
import unittest
from statistics import median

from tools.scientific_transients.forced_difference import aperture, paired_summary


class TestAperture(unittest.TestCase):
    def setUp(self):
        self.stamp = [[10.0]*11 for _ in range(11)]
        self.mask = [[True]*11 for _ in range(11)]

    def flux(self, scale=2):
        return aperture(self.stamp, self.mask, 5, 5, 1, 3, 5, scale)

    def test_signed_sum_and_gap(self):
        self.stamp[5][6] = 4
        self.stamp[5][7] = 100
        self.mask[5][7] = False
        self.assertEqual(self.flux(), -3)
        self.mask[5][8] = False
        self.assertIsNone(self.flux())

    def test_invalid_or_clipped(self):
        for scale in [True, 0, float('inf'), -1]:
            with self.assertRaises(ValueError):
                self.flux(scale)
        self.assertIsNone(aperture(self.stamp, self.mask, 4, 5, 1, 3, 5, 2))
        self.mask[5][5] = 1
        with self.assertRaises(ValueError):
            self.flux()
        self.mask[5][5] = True
        self.stamp[5][5] = math.nan
        with self.assertRaises(ValueError):
            self.flux()
        self.mask[5][5] = False
        self.assertIsNone(self.flux())

    def test_full_stamp_reference(self):
        rng = random.Random(20261221)
        for _ in range(150):
            x, y = [rng.uniform(4.5, 5.5) for _ in range(2)]
            samples = [(i, j, rng.uniform(-100, 100)) for i in range(11) for j in range(11)]
            for i, j, value in samples:
                self.stamp[j][i] = value
            sky = median(v for i, j, v in samples if 9 <= (i-x)**2+(j-y)**2 <= 16)
            values = [v for i, j, v in samples if (i-x)**2+(j-y)**2 <= 4]
            expected = (sum(values) - sky*len(values))/3
            self.assertAlmostEqual(aperture(self.stamp, self.mask, x, y, 2, 3, 4, 3), expected)


class TestControls(unittest.TestCase):
    def setUp(self):
        self.series = dict(t=[10, 4, 2], b=[2, 1, 4], a=[10, 4, 5], c=[1, None, 2])

    def test_matched_controls(self):
        s = paired_summary([1, 4, 7], self.series, 't', minimum=2)
        self.assertEqual(s['controlIds'], ['a', 'b'])
        self.assertEqual(s['excluded'], 1)
        self.assertEqual(s['epochs'][0]['ge'], 1)
        self.assertEqual(s['epochs'][0]['le'], 2)
        self.assertEqual(s['changes'][0]['median'], -3.5)
        self.assertEqual(s['changes'][1]['le'], 0)
        self.assertFalse(s['scientificAcceptance'])
        self.assertIsNone(s['significance'])

    def test_input_rejection(self):
        for times in [[1, 1, 2], [1, 3, 2], [False, 1, 2], [1, 2]]:
            with self.assertRaises(ValueError):
                paired_summary(times, self.series, 't', minimum=1)
        for target, minimum in [('c', 1), ('t', 3), ('missing', 1), ('t', True)]:
            with self.assertRaises(ValueError):
                paired_summary([1, 2, 3], self.series, target, minimum=minimum)
        self.series['c'][2] = math.inf
        with self.assertRaises(ValueError):
            paired_summary([1, 2, 3], self.series, 't', minimum=1)
