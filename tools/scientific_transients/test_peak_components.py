import math
import random
import unittest

from tools.scientific_transients.peak_components import components


def peak(x, y=0):
    return {"position": [(x/3600) % 360, y], "score": 1}


def run(rows, radius=1):
    return components(9, [1, 2, 3], rows, radius)["components"]


class PeakComponentsTests(unittest.TestCase):
    def test_chain(self):
        group, = run([[peak(0)], [peak(.75)], [peak(1.5)]])
        self.assertEqual(group, {"status": "ambiguous", "edges": 2,
                                 "members": [[1, 1], [2, 1], [3, 1]]})

    def test_competing(self):
        group, = run([[peak(0), peak(.1)], [peak(.3)], [peak(.4)]])
        self.assertEqual((group["status"], group["edges"]), ("ambiguous", 5))

    def test_wrap_poles_and_empty(self):
        rows = [[peak(-.1), peak(0, 90)], [peak(.1), peak(38000, 90)], [peak(0)]]
        self.assertEqual([x["status"] for x in run(rows)], ["triple", "pair"])
        self.assertEqual(run([[], [], []]), [])
        self.assertEqual(len(run([[peak(1)]*2, [], []])), 2)

    def test_invalid(self):
        for r in [True, 0, math.nan, 3601]:
            with self.assertRaisesRegex(ValueError, "RADIUS"):
                run([[], [], []], r)
        for frames in [[9, 2, 3], [1, 1, 3], [True, 2, 3], [1, 2]]:
            with self.assertRaisesRegex(ValueError, "FRAME_IDS"):
                components(9, frames, [[], [], []], 1)
        with self.assertRaisesRegex(ValueError, "PAIR_BUDGET"):
            run([[peak(0)]*600]*3)
        with self.assertRaisesRegex(ValueError, "POSITION"):
            run([[peak(0, 91)], [], []])

    def test_random_oracle(self):
        rng = random.Random(511)
        for _ in range(120):
            rows = [[peak(rng.uniform(-6, 6), rng.uniform(-.001, .001))
                     for _ in range(rng.randrange(8))] for _ in range(3)]
            graph = {}
            for e, table in enumerate(rows, 1):
                for i, row in enumerate(table, 1):
                    a, b = map(math.radians, row["position"])
                    p = math.cos(a)*math.cos(b), math.sin(a)*math.cos(b), math.sin(b)
                    graph[e, i] = p
            limit = 2*math.sin(math.radians(1/7200))
            adj = {v: {u for u in graph if v[0] != u[0]
                       and math.dist(graph[v], graph[u]) <= limit} for v in graph}
            seen = set()
            for group in run(rows):
                nodes = list(map(tuple, group["members"]))
                found = {nodes[0]}
                for _ in range(len(graph)):
                    found |= set().union(*(adj[v] for v in found))
                self.assertEqual(nodes, sorted(found))
                self.assertFalse(seen & found)
                seen |= found
                self.assertEqual(2*group["edges"], sum(len(adj[v]) for v in found))
                expected = "ambiguous"
                if all(adj[v] == found - {v} for v in found):
                    expected = {1: "single", 2: "pair", 3: "triple"}[len(found)]
                self.assertEqual(group["status"], expected)
            self.assertEqual(seen, set(graph))
