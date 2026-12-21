import unittest

from tools.scientific_transients.pair_review import review_pair


def record(fid, values=(1, 1, 1, 1)):
    stamp = [[0] * 13 for _ in range(13)]
    stamp[6][5:9] = values
    return fid, stamp, [[True] * 13 for _ in range(13)], 12


class PairReviewTests(unittest.TestCase):
    def test_broad(self):
        result = review_pair(record(1), record(2))
        self.assertEqual(result.status, "NO_SHAPE_FLAG")
        self.assertEqual(result.fractions, (.25, .25))

    def test_boundary_and_order(self):
        narrow = record(3, (3, 3, 2, 2))
        for pair in [(record(1), narrow), (narrow, record(1))]:
            result = review_pair(*pair)
            self.assertEqual(result.status, "REVIEW")
            self.assertEqual(result.flagged_frames, (3,))

    def test_both_impulses(self):
        result = review_pair(record(1, (0, 9, 0, 0)), record(2, (0, 0, 9, 0)))
        self.assertEqual(result.flagged_frames, (1, 2))
        self.assertEqual(result.fractions, (1, 1))

    def test_missing_preserves_other_flag(self):
        result = review_pair((1, None, None, None), record(2, (0, 0, 9, 0)))
        self.assertEqual(result.status, "UNRESOLVED")
        self.assertEqual(result.flagged_frames, (2,))
        self.assertEqual(result.missing_frames, (1,))

    def test_mask_saturation_flat(self):
        bad = record(1)
        bad[2][4][4] = False
        for item in (bad, record(1, (12, 0, 0, 0)), record(1, (0, 0, 0, 0))):
            self.assertEqual(review_pair(item, record(2)).status, "UNRESOLVED")

    def test_invalid_identity(self):
        for fid in (True, 1.0, -1, 0, "A", 2):
            with self.assertRaises(ValueError):
                review_pair(record(fid), record(2))

    def test_invalid_input_even_if_first_missing(self):
        for second in ((), (2, None, None, 2), record(2, (0, 0, float("nan"), 1))):
            with self.assertRaises(ValueError):
                review_pair((1, None, None, None), second)
