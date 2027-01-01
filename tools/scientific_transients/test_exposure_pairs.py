import itertools
import unittest

from .exposure_pairs import disjoint_pairs


class ExposurePairsTests(unittest.TestCase):
    def test_all_small_graphs(self):
        edges = list(itertools.product(range(1, 4), range(4, 7)))
        for mask in range(512):
            pairs = [p for i, p in enumerate(edges) if mask & (1 << i)]
            result = disjoint_pairs(pairs)
            self.assertEqual(result, disjoint_pairs(pairs[::-1] + pairs))
            self.assertTrue(set(result).issubset(pairs))
            self.assertEqual(len(set(itertools.chain(*result))), 2 * len(result))
            best = max(n for n in range(4)
                       for subset in itertools.combinations(pairs, n)
                       if len(set(itertools.chain(*subset))) == 2 * n)
            self.assertEqual(len(result), best)

    def test_shared_and_excluded(self):
        pairs = [(1, 5), (2, 5), (3, 5)]
        self.assertEqual(disjoint_pairs(pairs), ((1, 5),))
        self.assertEqual(disjoint_pairs(pairs, excluded=[5]), ())
        self.assertEqual(disjoint_pairs(pairs, excluded=[1]), ((2, 5),))
        self.assertEqual(disjoint_pairs([(1, 3), (1, 4), (2, 3)]),
                         ((1, 4), (2, 3)))

    def test_invalid(self):
        for bad in (None, [(1, 1)], [(1, 2), (2, 3)], [(False, 3)],
                    [(1, 2.0)], [(0, 3)], [(1, -1)], [(1,)], ['12']):
            with self.assertRaises(ValueError):
                disjoint_pairs(bad, excluded=[2])
        for bad in (None, [True], [-1], [1.0]):
            with self.assertRaises(ValueError):
                disjoint_pairs([], excluded=bad)
