import itertools
import unittest

from .coherent_pairs import balanced_peaks


def valid(rows):
    return (len({i for r in rows for i in r[:2]}) == 2 * len(rows)
            and all((a[2]-b[2])**2 + (a[3]-b[3])**2 <= 1
                    for a, b in itertools.combinations(rows, 2)))


class BalancedTests(unittest.TestCase):
    def test_all_subsets(self):
        rows = [(1, 3, 0, 0), (1, 4, 0, 1), (2, 3, 0, 0), (2, 4, 1, 0),
                (5, 7, 0, 1), (5, 8, 0, 0), (6, 7, 1, 0), (6, 8, 1, 1)]
        for mask in range(256):
            for banned in ((), (3,), (6,), (1, 8)):
                a, b = ([r for i, r in enumerate(rows) if mask & (1 << i)
                         and r[0] in band] for band in ((1, 2), (5, 6)))
                x, y = balanced_peaks(a, b, excluded=banned)
                self.assertEqual((x, y), balanced_peaks(a[::-1],
                                                        b[::-1], excluded=banned))
                self.assertTrue(set(x) <= set(a) and set(y) <= set(b))
                self.assertEqual(len(x), len(y))
                self.assertTrue(valid(x+y))
                self.assertFalse(any(i in banned for r in x+y for i in r[:2]))
                expected = max(n for n in range(3)
                               for u in itertools.combinations(a, n)
                               for v in itertools.combinations(b, n)
                               if valid(u+v) and not any(i in banned
                                   for r in u+v for i in r[:2]))
                self.assertEqual(len(x), expected)

    def test_shared_id_before_exclusion(self):
        for other in ((1, 3, 0, 0), (3, 1, 0, 0)):
            with self.assertRaises(ValueError):
                balanced_peaks([(1, 2, 0, 0)], [other], excluded=[1])

    def test_alternate_location_and_unequal_cardinality(self):
        a = [(1, 2, -3, 0), (1, 2, 0, 0), (3, 4, 0, 0)]
        b = [(5, 6, 0, -1)]
        x, y = balanced_peaks(a+a, b)
        self.assertEqual(len(x), 1)
        self.assertTrue(valid(x+y))
        self.assertEqual(y, tuple(b))
