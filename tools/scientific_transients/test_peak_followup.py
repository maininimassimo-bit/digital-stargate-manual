import copy
import unittest

from tools.scientific_transients.peak_followup import follow_up


def peak(ra, flag=None):
    return {"position": [ra, 0], "score": 12, "temporalFlag": flag}


class FollowUp(unittest.TestCase):
    def test_flagged_singletons_on_both_sides(self):
        for a, b in [([peak(1, True)], []), ([], [peak(1, True)])]:
            report = follow_up(10, 11, 12, a, b, 1)
            item, = report["retained"]
            self.assertEqual(item["status"], "UNMATCHED")
            self.assertIs(item["temporalFlag"], True)
            self.assertIsNone(item["otherRank"])
            for key in ("automaticRejection", "scientificAcceptance", "externalSubmission"):
                self.assertIs(report[key], False)

    def test_unique_and_ambiguous_neighbors(self):
        left = [peak(359.99999, True), peak(42), peak(43)]
        right = [peak(42, False), peak(42), peak(0)]
        before = copy.deepcopy([left, right])
        report = follow_up(8, 2, 1, left, right, 1)
        self.assertEqual([left, right], before)
        rows = report["retained"]
        self.assertEqual([x["neighbors"] for x in rows], [1, 2, 0, 1, 1, 1])
        self.assertEqual([x["otherRank"] for x in rows], [3, None, None, None, None, 1])
        self.assertEqual([x["status"] for x in rows], [
            "ISOLATED_PAIR", "AMBIGUOUS", "UNMATCHED",
            "AMBIGUOUS", "AMBIGUOUS", "ISOLATED_PAIR"])
        self.assertEqual([x["temporalFlag"] for x in rows], [True, None, None, False, None, None])
        left[0]["position"][0] = 15
        self.assertEqual(rows[0]["position"][0], 359.99999)

    def test_invalid_or_missing_evidence(self):
        for row in [peak(1, 1), peak(1, "false"), peak(float("nan")), {}, None]:
            with self.assertRaises(ValueError):
                follow_up(1, 2, 3, [], [row], 1)
        with self.assertRaisesRegex(ValueError, "FRAME_IDS"):
            follow_up(1, 2, 2, [], [], 1)
        with self.assertRaisesRegex(ValueError, "PAIR_BUDGET"):
            follow_up(1, 2, 3, [peak(1)] * 1001, [peak(1)] * 1000, 1)
        self.assertEqual(follow_up(1, 2, 3, [], [], 1)["retained"], [])
