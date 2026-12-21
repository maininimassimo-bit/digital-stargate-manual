import unittest

from tools.scientific_transients.reference_stability import compare_references


def grid(*positions):
    return [{"ref": a, "obs": x, "peaks": [
        {"position": [(v / 3600) % 360, 0], "score": 1} for v in seq
    ]} for (a, x), seq in zip([(1, 3), (1, 4), (2, 3), (2, 4)], positions)]


class ReferenceStability(unittest.TestCase):
    def test_wrap_permutation(self):
        r = compare_references(grid([0, 7], [7, -.1], [0, 7], [.2, 7]), 1)
        self.assertEqual([x["ranks"] for x in r["groups"]], [[1, 2, 1, 1], [2, 1, 2, 2]])
        self.assertAlmostEqual(r["groups"][0]["maxArcsec"], .3)
        self.assertFalse(r["scientificAcceptance"] or r["externalSubmission"])

    def test_shared_only(self):
        r = compare_references(grid([0], [0], [5], [5]), 1)
        self.assertEqual([c["isolated"] for c in r["comparisons"]], [1, 0, 0, 0, 0, 1])
        self.assertEqual(r["groups"], [])

    def test_not_just_anchor(self):
        self.assertEqual(compare_references(grid([0], [.8], [-.8], [0]), 1)["groups"], [])

    def test_ambiguity_away_from_anchor(self):
        r = compare_references(grid([0], [.6], [.6, 1.4], [0]), 1)
        self.assertEqual(r["comparisons"][3], {"catalogs": [2, 3], "edges": 2, "isolated": 0})
        self.assertFalse(r["groups"])

    def test_empty(self):
        self.assertFalse(compare_references(grid([], [0], [0], [0]), 1)["groups"])

    def test_layout(self):
        for i, key, v in [(1, "obs", 3), (3, "ref", 1), (0, "obs", 2), (0, "ref", True)]:
            rows = grid(*([[0]] * 4))
            rows[i][key] = v
            with self.assertRaises(ValueError):
                compare_references(rows, 1)

    def test_limits(self):
        with self.assertRaisesRegex(ValueError, "BUDGET"):
            compare_references(grid(*([[0]*409] * 4)), 1)
        for radius in (True, float("nan"), 0, 3601):
            with self.assertRaises(ValueError):
                compare_references(grid([], [], [], []), radius)
