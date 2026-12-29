import math
import unittest

from tools.scientific_transients.crossed_calibration import sensitivity


class CrossedTests(unittest.TestCase):
    def setUp(self):
        self.s = {c: str(c) for c in range(1, 60)}
        self.r = {c: ("ref", "v1", str(c)) for c in self.s}

    def test_partial_overlap(self):
        self.s.update({2: "1", 3: "1"})
        self.r.update({3: self.r[2], 4: self.r[2]})
        v = sensitivity(self.s, dict(reversed(list(self.r.items()))), .25, .5)
        self.assertEqual((v["union"], v["overlap"]), (5, 1))
        p = v["hypothetical_upper95"]
        q = 1 - p
        self.assertAlmostEqual((q**.25)**59 * (q**.25)**57 * (q**.5)**57, .05)

    def test_missing_is_not_a_shared_label(self):
        self.s.update({1: None, 2: None})
        v = sensitivity(self.s, self.r, 1, 0)
        self.assertEqual((v["missing"], v["star_groups"], v["union"]), (2, 59, 0))
        self.assertAlmostEqual(v["hypothetical_upper95"], 1 - .05**(1/59))

    def test_endpoints(self):
        s = dict.fromkeys(self.s, "flat")
        r = dict.fromkeys(self.r, self.r[1])
        for x, y in ((1, 0), (0, 1), (.5, .5), (.8, .2)):
            v = sensitivity(s, r, x, y)
            self.assertEqual(v["overlap"], 1711)
            self.assertAlmostEqual(v["hypothetical_upper95"], .95)
        self.assertAlmostEqual(sensitivity(s, r, 0, 0)["hypothetical_upper95"],
                               1 - .05**(1/59))

    def test_reject_invalid(self):
        for x, y in ((True, 0), (-1, 0), (0, math.nan), (math.inf, 0),
                     (.6, .6), (1, 1e-20), ("0", 0)):
            with self.assertRaises(ValueError):
                sensitivity(self.s, self.r, x, y)
        for k in (0, 60, 63, True, 1.0):
            s = self.s.copy()
            s[k] = s.pop(1)
            with self.assertRaises(ValueError):
                sensitivity(s, self.r, 0, 0)
        for label in ("", " ref", "x\n", 1, []):
            with self.assertRaises(ValueError):
                sensitivity({**self.s, 1: label}, self.r, 0, 0)
        for ref in (None, ("a", "b"), ("a", "", "b"), "abc"):
            with self.assertRaises(ValueError):
                sensitivity(self.s, {**self.r, 1: ref}, 0, 0)
