import unittest
from itertools import product
from random import Random

from tools.scientific_transients.peak_quartets import quartets


def rows(*tables):
    return [dict(earlier=a, later=b, peaks=[
        dict(xy=[x, y], sign=s, score=1) for x, y, s in table])
        for (a, b), table in zip(product([1, 2], [3, 4]), tables)]


def run(data):
    return quartets([1, 2], [3, 4], data, 1)


class QuartetTests(unittest.TestCase):
    def test_sign_and_rank(self):
        p = (0, 0, 1)
        data = rows([(0, 0, -1), p], [p], [p], [(1, 0, 1)])
        result = run(data)
        a, b = result["components"]
        self.assertEqual((a["status"], b["status"], b["edges"]), ("single", "quartet", 6))
        self.assertEqual(b["members"][0], [1, 3, 2])
        self.assertFalse(result["scientificAcceptance"] or result["externalSubmission"])

    def test_ambiguity(self):
        p = (0, 0, 1)
        for data in (rows([p, p], [p], [p], [p]),
                     rows([p], [(1, 0, 1)], [(2, 0, 1)], [(3, 0, 1)])):
            self.assertEqual([x["status"] for x in run(data)["components"]], ["ambiguous"])

    def test_validation(self):
        data = rows([(0, 0, 1)], [], [], [])
        for field, value in [("xy", [True, 1]), ("xy", [0, float("nan")]),
                             ("sign", True), ("sign", 0), ("score", float("inf"))]:
            bad = rows([(0, 0, 1)], [], [], [])
            bad[0]["peaks"][0][field] = value
            with self.assertRaises(ValueError):
                run(bad)
        with self.assertRaises(ValueError):
            run(data[::-1])
        with self.assertRaises(ValueError):
            quartets([1, 1], [3, 4], data, 1)
        for radius in (True, 0, -1, float("nan")):
            with self.assertRaises(ValueError):
                quartets([1, 2], [3, 4], data, radius)
        with self.assertRaisesRegex(ValueError, "PAIR_BUDGET"):
            run(rows(*([[(0, 0, 1)]*500]*4)))

    def test_random_graphs(self):
        rng = Random(231)
        for _ in range(120):
            data = rows(*[[(rng.randrange(4), rng.randrange(4), rng.choice([-1, 1]))
                           for _ in range(rng.randrange(7))] for _ in range(4)])
            pts = {(t["earlier"], t["later"], i): p for t in data
                   for i, p in enumerate(t["peaks"], 1)}
            adj = {v: {u for u, q in pts.items() if u[:2] != v[:2]
                       and q["sign"] == p["sign"]
                       and sum((x-y)**2 for x, y in zip(q["xy"], p["xy"])) <= 1}
                   for v, p in pts.items()}
            seen = set()
            for group in run(data)["components"]:
                members = set(map(tuple, group["members"]))
                start = next(iter(members))
                expected = {start}
                pending = [start]
                while pending:
                    new = adj[pending.pop()] - expected
                    expected.update(new)
                    pending.extend(new)
                self.assertEqual(members, expected)
                self.assertFalse(seen & members)
                seen.update(members)
                self.assertEqual(group["sign"], pts[start]["sign"])
                complete = all(adj[v] == members-{v} for v in members)
                self.assertEqual(group["status"] == "quartet", complete and len(members) == 4)
                self.assertEqual(group["status"] == "ambiguous", not complete)
            self.assertEqual(seen, set(pts))
