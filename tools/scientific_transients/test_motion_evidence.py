import unittest

from tools.scientific_transients.motion_evidence import concentration, evaluate


def stamp(size):
    return [int(abs(i // 13 - 6) <= size and abs(i % 13 - 6) <= size) for i in range(169)]


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.originals = [(i, f"{i}:42:34", stamp(1)) for i in range(1, 5)]
        self.checks = [(i, [f"{i}:42:34"]) for i in range(5, 9)]

    def test_fixed_source_survives(self):
        evidence = evaluate(self.originals, self.checks)
        self.assertTrue(evidence.fixed_pixel)
        self.assertTrue(evidence.review_candidate)
        self.assertEqual(evidence.fractions, (1 / 9,) * 4)

    def test_sky_and_scale(self):
        a = [-10 + 3 * x for x in stamp(1)]
        a[0] = -100
        self.assertEqual(concentration(a), 1 / 9)

    def test_shape_and_movement_are_distinct(self):
        narrow = [(i, f"{i}:{i}:34", stamp(0)) for i in range(1, 5)]
        e = evaluate(narrow[:2] + self.originals[2:], self.checks)
        self.assertFalse(e.fixed_pixel)
        self.assertFalse(e.shape_pass)
        self.assertFalse(e.review_candidate)

    def test_missing_and_ambiguous(self):
        self.checks[:2] = [(5, []), (6, ["6:1:2", "6:3:4"])]
        e = evaluate(self.originals, self.checks)
        self.assertEqual(e.match_counts, (0, 2, 1, 1))
        self.assertFalse(e.review_candidate)

    def test_reused_frame_and_duplicate_key(self):
        for row in ((1, []), (5, ["5:0:1"] * 2), (True, []), (5, None)):
            with self.assertRaises(ValueError):
                evaluate(self.originals, [row] + self.checks[1:])

    def test_malformed(self):
        for key in ("1:01:2", "1:2:-1", "2:1:2", "1:1", None, "1:2:\uff13"):
            with self.assertRaises(ValueError):
                evaluate([(1, key, stamp(1))] + self.originals[1:], self.checks)
        with self.assertRaises(ValueError):
            evaluate(self.originals[:3], self.checks)

    def test_invalid_flux(self):
        for pixels in ([3] * 169, stamp(1)[:-1], [float("nan")] * 169,
                       [float("inf")] * 169, [False] * 169):
            with self.assertRaises(ValueError):
                concentration(pixels)
