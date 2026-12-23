import math
import unittest

from tools.scientific_transients.gaia_epoch import (
    covered_pairs, estimate_covered, propagate,
)


class EpochTests(unittest.TestCase):
    def test_motion(self):
        for d in (-90, -60, 0, 60, 90):
            a, b = propagate(345, d, 2000, -3000, 2016)
            self.assertAlmostEqual(a, 345)
            self.assertAlmostEqual(b, d)
        for t in (2015, 2017):
            a, b = propagate(0, 60, 1000, 0, t)
            self.assertAlmostEqual((a+180) % 360-180, (t-2016)*2/3600, 10)
            self.assertAlmostEqual(b, 60, 8)
        self.assertAlmostEqual(propagate(45, 90, 0, 1000, 2017)[0], 225)
        self.assertAlmostEqual(propagate(45, -90, 0, -1000, 2017)[0], 225)

    def test_bounds(self):
        for i, bad in enumerate((360, 91, math.inf, math.nan, True)):
            args = [0, 0, 1, 1, 2024]
            args[i] = bad
            with self.assertRaises(ValueError):
                propagate(*args)
        with self.assertRaises(ValueError):
            propagate(10, 10, 1, 1, 2017, ref_epoch=2015.5)

    def test_crossed_disks(self):
        def match(ir, cr):
            return covered_pairs([(0, (10, 0))], [("1", (11, 0))],
                                 image_disk=((0, 0), ir), reference_disk=((5, 0), cr))
        self.assertTrue(match(19.01, 13.01))
        self.assertFalse(match(19, 14))
        self.assertFalse(match(20, 13))
        with self.assertRaises(ValueError):
            match(20, math.nan)

    def test_ambiguity_before_disk_filter(self):
        disk = ((0, 0), 20)
        pairs = covered_pairs([(0, (11, 0)), (1, (15, 0))], [("1", (11, 0))],
                              image_disk=disk, reference_disk=disk)
        self.assertFalse(pairs)

    def test_insufficient_coverage(self):
        refs = [(str(i), (20*i, 0)) for i in range(1, 101)]
        peaks = [(i, (20*i+0.5, 0)) for i in range(1, 101)]
        def run(radius):
            return estimate_covered(peaks, refs, ((0, 0),)*4,
                                    image_disk=((0, 0), 2100),
                                    reference_disk=((0, 0), radius))
        self.assertEqual(run(2100).subtract_arcsec, (0.5, 0))
        with self.assertRaisesRegex(ValueError, "SUPPORT"):
            run(200)
