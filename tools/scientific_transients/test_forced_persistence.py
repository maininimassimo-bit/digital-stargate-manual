import unittest
from itertools import product

from tools.scientific_transients.forced_persistence import measure, persistence

try:
    import numpy as np
except ImportError:
    np = None


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.peak = dict(xy=[3, -1], sign=1, score=4.)
        self.rows = [dict(earlier=i, later=j, xy=[3, -1], flux=10., score=2.5)
                     for i, j in product([1, 2], [3, 4])]

    def run_check(self):
        return persistence([1, 2], [3, 4], self.peak, self.rows, 2)

    def test_sign_threshold_and_order(self):
        for sign in (-1, 1):
            self.peak["sign"] = sign
            for mask in product([True, False], repeat=4):
                for row, flag in zip(self.rows, mask):
                    row.update(score=sign*(2.5 if flag else 2), flux=sign*10)
                result = self.run_check()
                self.assertEqual(result["allFour"], all(mask))
                self.assertEqual(result["disjointCount"],
                                 int(mask[0] and mask[3])+int(mask[1] and mask[2]))
                self.rows.reverse()
                self.assertEqual(self.run_check(), result)
                self.rows.reverse()

    def test_invalid_or_incomplete(self):
        for key, value in (("earlier", True), ("later", 4), ("later", 5),
                           ("flux", float("nan")), ("score", float("inf")),
                           ("xy", [-1, 3]), ("xy", [3, False])):
            with self.subTest(key=key):
                original = self.rows[0]
                self.rows[0] = dict(original, **{key: value})
                with self.assertRaises(ValueError):
                    self.run_check()
                self.rows[0] = original
        self.rows.pop()
        with self.assertRaises(ValueError):
            self.run_check()

    def test_flux_and_peak_gate(self):
        self.rows[1]["flux"] = -1
        self.assertFalse(self.run_check()["allFour"])
        self.peak["score"] = 3
        with self.assertRaises(ValueError):
            self.run_check()


@unittest.skipIf(np is None, "requires NumPy")
class MeasurementTests(unittest.TestCase):
    def setUp(self):
        y, x = np.mgrid[-50:51, -50:51]
        self.xy = [-3.25, 7.5]
        self.image = (30 + x - y + 1000*np.exp(-((x+3.25)**2+(y-7.5)**2)/8)/(8*np.pi))
        self.mask = np.zeros_like(x, dtype=bool)

    def test_plane_and_axis_order(self):
        m = measure(self.image, self.mask, self.xy, 2)
        self.assertAlmostEqual(m["flux"], 1000.)
        region = self.image[36:65, 36:65]
        center = np.median(region)
        scale = np.median(abs(region-center))*1.4826
        expected = np.average(self.image[57:59, 46:48].mean(axis=0), weights=[1, 3])
        self.assertAlmostEqual(m["score"], (expected-center)/scale)

    def test_invalid_support(self):
        self.mask[69, 47] = True
        with self.assertRaises(ValueError):
            measure(self.image, self.mask, self.xy, 2)
        self.mask.fill(False)
        for img in (np.ma.array(self.image), self.image*0, self.image*np.nan):
            with self.assertRaises(ValueError):
                measure(img, self.mask, self.xy, 2)
