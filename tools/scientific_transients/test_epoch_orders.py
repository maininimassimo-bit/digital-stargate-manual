import unittest
from itertools import combinations, product

from tools.scientific_transients.epoch_orders import epoch_orders

IDS = [4, 3, 7, 9]


def rows(signs):
    return [dict(earlier=a, later=b, peaks=[dict(position=[0, 0], sign=s)] if s else [])
            for (a, b), s in zip(combinations(IDS, 2), signs)]


class EpochOrdersTest(unittest.TestCase):
    def test_all_tournaments(self):
        compatible = set()
        for signs in product([-1, 1], repeat=6):
            component, = epoch_orders(IDS, rows(signs), 2)["components"]
            if component["orders"]:
                order, = component["orders"]
                compatible.add(tuple(order))
                self.assertTrue(component["repeated"])
            else:
                self.assertEqual(component["status"], "contradiction")
                self.assertFalse(component["repeated"])
        self.assertEqual(len(compatible), 24)

    def test_turnover(self):
        result = epoch_orders(IDS, rows([1, 1, 0, -1, -1, -1]), 2)
        c, = result["components"]
        self.assertEqual(c["orders"], [[4, 9, 7, 3], [9, 4, 7, 3]])
        self.assertEqual(c["disjointPairings"], 2)
        self.assertFalse(result["scientificAcceptance"] or result["externalSubmission"])

    def test_single_cover(self):
        r = rows([1, 0, 0, 0, 0, -1])
        r[0]["peaks"][0]["position"] = [359.9999, 0]
        c, = epoch_orders(IDS, r, 1)["components"]
        self.assertEqual(len(c["orders"]), 6)
        self.assertFalse(c["repeated"])
        self.assertEqual(c["members"], [[4, 3, 1], [7, 9, 1]])

    def test_poles(self):
        r = rows([1]*6)
        for i, row in enumerate(r):
            row["peaks"][0]["position"] = [30*i, 90]
        c, = epoch_orders(IDS, r, 0.001)["components"]
        self.assertEqual(c["orders"], [IDS])

    def test_chain_and_duplicate(self):
        r = rows([1]*6)
        for i in range(3):
            r[i]["peaks"][0]["position"] = [0, i*0.8/3600]
        c, = epoch_orders(IDS, r, 1)["components"]
        self.assertEqual(c["status"], "ambiguous")
        r[0]["peaks"].append(r[0]["peaks"][0])
        c, = epoch_orders(IDS, r, 2)["components"]
        self.assertFalse(c["repeated"])
        self.assertEqual(c["orders"], [])

    def test_reject(self):
        r = rows([1]*6)
        for x in [r[::-1], r[:5], rows([True]*6), rows([2]*6)]:
            with self.assertRaises(ValueError):
                epoch_orders(IDS, x, 2)
        for v in [0, -1, True, float("nan"), 3601]:
            with self.assertRaises(ValueError):
                epoch_orders(IDS, r, v)
        for pos in [[True, 1], [360, 0], [1, -91], [1, float("inf")]]:
            r[0]["peaks"][0]["position"] = pos
            with self.assertRaises(ValueError):
                epoch_orders(IDS, r, 2)
        with self.assertRaises(ValueError):
            epoch_orders([1]*4, r, 2)
        with self.assertRaises(ValueError):
            epoch_orders(IDS, [dict(r[0], peaks=[None]*1401)]+r[1:], 2)

    def test_empty(self):
        self.assertEqual(epoch_orders(IDS, rows([0]*6), 2)["components"], [])
