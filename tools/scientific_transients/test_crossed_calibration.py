import math
import unittest

from tools.scientific_transients.crossed_calibration import from_triplets, sensitivity


class TripletTests(unittest.TestCase):
    def setUp(self):
        self.plan = tuple((c, tuple(str(3*c-j) for j in range(3))) for c in range(1, 60))
        self.masks = tuple((i, c, f"family_x_{c:02d}.fits", "r")
                           for c, ids in self.plan for i in ids)
        self.headers = tuple((i, "ref", "v1", "r") for i, *_ in self.masks)

    def test_order_and_suffix(self):
        result = from_triplets(self.plan, self.masks[::-1], self.headers, 1, 0)
        self.assertEqual(result["overlap"], 1711)
        masks = tuple((i, c, None if c == 1 else n, b) for i, c, n, b in self.masks)
        result = from_triplets(self.plan, masks, self.headers, 1, 0)
        self.assertEqual((result["missing"], result["star_pairs"]), (1, 1653))

    def test_membership(self):
        tables = self.plan, self.masks, self.headers
        for k, table in enumerate(tables):
            for bad in (table[:-1], table[1:] + table[1:2], list(table)):
                with self.assertRaises(ValueError):
                    from_triplets(*tables[:k], bad, *tables[k+1:], 0, 0)
        for row in ((1, ("3", "2", "4")), (True, ("3", "2", "1")),
                    (1, ("03", "2", "1")), (1, ("3", "2"))):
            with self.assertRaises(ValueError):
                from_triplets((row,) + self.plan[1:], self.masks, self.headers, 0, 0)

    def test_reject_drift(self):
        for row in (("3", 2, "family_x_02.fits", "r"), ("3", 1, None, "r"),
                    ("3", 1, "other_01.fits", "r"), ("3", 1, "family_x_02.fits", "r"),
                    ("3", 1, "family_x_01.fits", "i")):
            with self.assertRaises(ValueError):
                from_triplets(self.plan, (row,) + self.masks[1:], self.headers, 0, 0)
        for row in (("3", "ref", "v2", "r"), ("3", "other", "v1", "r"),
                    ("3", "ref", "v1", "g"), ("999", "ref", "v1", "r")):
            with self.assertRaises(ValueError):
                from_triplets(self.plan, self.masks, (row,) + self.headers[1:], 0, 0)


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
