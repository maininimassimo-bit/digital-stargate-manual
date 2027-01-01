import itertools
import unittest

from .coherent_pairs import coherent_peaks


class CoherentPairsTests(unittest.TestCase):
    def test_exhaustive_subsets(self):
        rows = [(1, 4, 0, 0), (1, 4, 1, 0), (1, 5, 0, 1),
                (2, 4, 0, 0), (2, 6, 1, 1), (3, 5, -1, 0),
                (3, 6, 0, 0), (3, 6, 0, 1)]
        for mask in range(256):
            sample = [p for i, p in enumerate(rows) if mask & (1 << i)]
            for banned in ((), (1,), (5,), (2, 6)):
                def valid(group):
                    ids = {e for row in group for e in row[:2]}
                    return (len(ids) == 2 * len(group) and not ids.intersection(banned)
                            and all((a[2]-b[2])**2 + (a[3]-b[3])**2 <= 1
                                    for a, b in itertools.combinations(group, 2)))

                result = coherent_peaks(sample, excluded=banned)
                self.assertTrue(valid(result))
                self.assertTrue(set(result).issubset(sample))
                self.assertEqual(result, coherent_peaks(sample[::-1] + sample, excluded=banned))
                self.assertEqual(len(result), max(
                    n for n in range(4) for g in itertools.combinations(sample, n) if valid(g)))

    def test_reject_invalid_inputs_even_if_excluded(self):
        for rows in (None, [(1, 2)], [(1, 2, False, 0)], [(1, 2, 0, 1.0)],
                     [(1, 2, 0, 0), (2, 3, 100, 100)], [(1, 1, 0, 0)],
                     [(0, 1, 0, 0)], [(True, 1, 0, 0)]):
            with self.assertRaises(ValueError):
                coherent_peaks(rows, excluded=[1])
        for banned in (None, [True], [0], [-1]):
            with self.assertRaises(ValueError):
                coherent_peaks([], excluded=banned)
