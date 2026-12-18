import math
import unittest

from tools.scientific_transients.peak_pairs import associate


def peak(ra, dec=0, score=1):
    return {"position": [ra, dec], "score": score}


class PeakPairs(unittest.TestCase):
    def test_wrap_and_pole(self):
        for a, b, d in [(peak(359.9999), peak(0.0001), .72),
                        (peak(0, 90), peak(179, 90), 0),
                        (peak(0, -89.9999), peak(180, -89.9999), .72)]:
            pair, = associate(1, 2, 3, [a], [b], 1)["isolated"]
            self.assertAlmostEqual(pair["separation"], d, places=7)

    def test_ambiguity_including_duplicate_and_chained_edges(self):
        for a, b, count in [([peak(0)]*2, [peak(0)], 2),
                            ([peak(0)], [peak(0)]*2, 2),
                            ([peak(0), peak(.0004)], [peak(.0002), peak(.0006)], 3)]:
            result = associate(1, 2, 3, a, b, 1)
            self.assertEqual(result["edges"], count)
            self.assertEqual(result["isolated"], [])

    def test_rank_and_ties(self):
        a = [peak(1, score=10), peak(2, score=4), peak(3, score=4)]
        b = [peak(2, score=5), peak(3, score=8), peak(1, score=1)]
        out = associate(10, 11, 12, a, b, 1)
        self.assertEqual([p["ranks"] for p in out["isolated"]], [[2,1], [3,2], [1,3]])
        self.assertFalse(out["scientificAcceptance"])
        self.assertFalse(out["externalSubmission"])

    def test_empty_and_antipodes(self):
        for b in [[], [peak(180)]]:
            self.assertEqual(associate(1, 2, 3, [peak(0)], b, 1)["edges"], 0)

    def test_boundary(self):
        a, b = [peak(0)], [peak(0, 1/3600)]
        d = associate(1, 2, 3, a, b, 2)["isolated"][0]["separation"]
        self.assertAlmostEqual(d, 1)
        self.assertEqual(associate(1, 2, 3, a, b, d)["edges"], 1)
        self.assertEqual(associate(1, 2, 3, a, b, math.nextafter(d, 0))["edges"], 0)

    def test_reject_invalid(self):
        for row in [peak(-1), peak(360), peak(0, 91), peak(True), peak(math.nan),
                    peak(0, score=math.inf), peak(0, score=0), {}, None,
                    {"position": [0], "score": 1}, dict(peak(1), extra=True)]:
            with self.assertRaises(ValueError):
                associate(1, 2, 3, [], [row], 1)
        for radius in [0, -1, True, math.nan, math.inf, 3601, 10**400]:
            with self.assertRaises(ValueError):
                associate(1, 2, 3, [], [], radius)
        for ids in [(1, 1, 2), (1, 2, 2), (1, 2, 1), (0, 2, 3), (True, 2, 3)]:
            with self.assertRaises(ValueError):
                associate(*ids, [], [], 1)

    def test_budget(self):
        with self.assertRaisesRegex(ValueError, "PAIR_BUDGET"):
            associate(1, 2, 3, [peak(0)]*1001, [peak(0)]*1000, 1)
        with self.assertRaisesRegex(ValueError, "CATALOG"):
            associate(1, 2, 3, [], [peak(0)]*4097, 1)

