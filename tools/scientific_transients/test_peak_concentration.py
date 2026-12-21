import math
import unittest

from tools.scientific_transients.peak_concentration import (
    four_epoch_concentration, peak_fraction,
)


def frame(n=1):
    stamp = [[-2.0] * 13 for _ in range(13)]
    for i in range(n):
        stamp[6][5+i] = 4.0
    return stamp, [[True] * 13 for _ in range(13)], 12.0


class ConcentrationTests(unittest.TestCase):
    def test_single_and_multiple_peaks(self):
        for n in range(1, 5):
            self.assertAlmostEqual(peak_fraction(*frame(n)), 1/n)

    def test_pixelwise_background_and_outer_ring(self):
        stamp, valid, sat = frame()
        stamp[6][6] = 0
        stamp[6][7] = -9
        stamp[0][0] = 2
        self.assertAlmostEqual(peak_fraction(stamp, valid, sat), 6/12)

    def test_median_of_four(self):
        result = four_epoch_concentration([frame(n) for n in (1, 4, 3, 2)])
        self.assertEqual(result.fractions, (1, .25, 1/3, .5))
        self.assertAlmostEqual(result.median_fraction, 5/12)

    def test_invalid_support_and_saturation(self):
        stamp, mask, sat = frame()
        self.assertIsNone(peak_fraction(stamp, mask, 4))
        mask[0][0] = False
        self.assertIsNone(peak_fraction(stamp, mask, sat))
        self.assertIsNone(four_epoch_concentration([frame()] * 3 + [(stamp, mask, sat)]))
        self.assertIsNone(peak_fraction(*frame(0)))

    def test_schema(self):
        stamp, mask, sat = frame()
        for bad in ([], [frame()] * 3, [frame()] * 5, [()] * 4):
            with self.assertRaises(ValueError):
                four_epoch_concentration(bad)
        with self.assertRaises(ValueError):
            peak_fraction(stamp[:-1], mask, sat)
        with self.assertRaises(ValueError):
            peak_fraction(stamp, mask, math.nan)
        mask[0][1] = 1
        with self.assertRaises(ValueError):
            peak_fraction(stamp, mask, sat)

    def test_bad_values(self):
        for value in (True, math.nan, math.inf, 10**400, "1"):
            stamp, mask, sat = frame()
            stamp[6][6] = value
            with self.assertRaises(ValueError):
                peak_fraction(stamp, mask, sat)
