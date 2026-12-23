import math
import random
import unittest

from tools.scientific_transients.gaia_pairs import estimate_field, pair_catalogs


class PairsTests(unittest.TestCase):
    def test_strict_boundaries(self):
        for x in (-16, 0, 16):
            p = [(0, (x, 0))]
            s = [("1", (x, 0))]
            self.assertEqual(len(pair_catalogs(p, s)), 1)
            self.assertFalse(pair_catalogs(p, [("1", (x, 2))]))
            self.assertTrue(pair_catalogs(p, [("1", (x, math.nextafter(2, 0)))]))
            for d in (0, 1, 2, 8, math.nextafter(8, 9)):
                self.assertEqual(bool(pair_catalogs(p, s+[("2", (x, d))])), d > 8)
                self.assertEqual(bool(pair_catalogs(p+[(1, (x, -d))], s)), d > 8)

    def test_bad_rows_even_if_unmatched(self):
        for key in ("0", "01", True, 1, "３", str(2**63)):
            with self.assertRaises(ValueError):
                pair_catalogs([], [(key, (0, 0))])
        for rows in [[(0, (0, 0)), (0, (200, 200))], [(False, (0, 0))],
                     [(0, (math.nan, 0))], [(1, (0, 3601))], [(3,)]]:
            with self.assertRaises(ValueError):
                pair_catalogs(rows, [])
        with self.assertRaises(ValueError):
            pair_catalogs([], [("1", (1, 1)), ("1", (2, 2))])

    def test_brute_force(self):
        rng = random.Random(20261223)
        def point():
            return tuple(rng.uniform(-50, 50) for _ in range(2))
        for _ in range(250):
            p = [(i, point()) for i in range(32)]
            s = [(str(i+1), point()) for i in range(32)]
            s += [(str(i+100), (x+0.2, y-0.1)) for i, (x, y) in p[:10]]
            expected = []
            for i, a in p:
                for k, b in s:
                    if (math.dist(a, b) < 2
                            and all(math.dist(a, z) > 8 for l, z in s if k != l)
                            and all(math.dist(b, z) > 8 for l, z in p if i != l)):
                        expected.append((k, i, a, b))
            self.assertEqual(pair_catalogs(reversed(p), reversed(s)), tuple(expected))

    def test_pipeline(self):
        refs = [(str(i), (20*i, 0)) for i in range(1, 101)]
        peaks = [(i, (20*i+0.5, 0)) for i in range(1, 101)]
        result = estimate_field(peaks, refs, ((0, 0),)*4)
        self.assertEqual(result.subtract_arcsec, (0.5, 0))
        self.assertEqual(result.training+result.check, 100)
        # Although the extra detection lies inside the target exclusion,
        # it must invalidate the nearby star before fitting the translation.
        result = estimate_field(peaks+[(101, (14, 0))], refs, ((0, 0),)*4)
        self.assertEqual(result.training+result.check, 99)
