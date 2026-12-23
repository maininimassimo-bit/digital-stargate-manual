import hashlib
import unittest

from tools.scientific_transients.gaia_translation import estimate


TARGETS = ((0, 0), (1, 0), (2, 0), (3, 0))


def sample(a=0.25, b=0.25):
    train, check = [], []
    for i in range(1, 501):
        source = str(i)
        held = hashlib.sha256(source.encode()).hexdigest()[0] in "0123"
        x = i * 5 + 20
        (check if held else train).append(
            (source, i, (x + (b if held else a), 0), (x, 0)))
    return train, check


class GaiaTests(unittest.TestCase):
    def test_exact_support(self):
        t, c = sample()
        rows = t[:20]+c[:5]
        result = estimate(rows, TARGETS)
        self.assertEqual(result.subtract_arcsec, (0.25, 0))
        self.assertEqual((result.before, result.after), (0.25, 0))
        self.assertEqual(estimate(reversed(rows), TARGETS), result)
        for missing in (rows[1:], rows[:-1]):
            with self.assertRaisesRegex(ValueError, "SUPPORT"):
                estimate(missing, TARGETS)

    def test_abstain(self):
        for v in (0, -0.25, 0.125):
            t, c = sample(b=v)
            self.assertIsNone(estimate(t+c, TARGETS).subtract_arcsec)

    def test_exclude_all_centers(self):
        t, c = sample()
        for i in range(4):
            centers = list(TARGETS)
            centers[i] = (10, 0)
            for x, expected in ((25, 25), (25.01, 26)):
                obs = ("999", 999, (x, 0), (x, 0))
                r = estimate(t[:20]+c[:5]+[obs], tuple(centers))
                self.assertEqual(r.training+r.check, expected)

    def test_invalid_before_exclusion(self):
        t, c = sample()
        good = ("999", 999, (0, 0), (0, 0))
        for k, bad in [(0, "0"), (0, "01"), (0, "９"), (0, str(2**63)),
                       (0, t[0][0]), (1, True), (1, c[0][1]), (1, -1),
                       (2, (0, float("nan"))), (3, (0, 2)), (2, (True, 1)),
                       (2, (0, 3601)), (3, (0, float("inf")))]:
            row = good[:k]+(bad,)+good[k+1:]
            with self.assertRaises(ValueError):
                estimate(t+c+[row], TARGETS)

    def test_held_partition(self):
        t, c = sample()
        results = [estimate(t+c, TARGETS, i) for i in range(4)]
        self.assertEqual(results[0].check, len(c))
        self.assertEqual(sum(r.check for r in results), 500)
        for bad in (-1, 4, True, 2.0):
            with self.assertRaisesRegex(ValueError, "FOLD"):
                estimate(t+c, TARGETS, bad)
        with self.assertRaisesRegex(ValueError, "TARGETS"):
            estimate(t+c, TARGETS[:3])

    def test_outlier_robustness_and_sign(self):
        t, c = sample()
        rows = [(s, i, (x+0.5, y-0.125), (x, y))
                for s, i, _, (x, y) in t+c]
        rows[0] = (rows[0][0], rows[0][1], (100, 1), (100, 0))
        self.assertEqual(estimate(rows, TARGETS).subtract_arcsec, (0.5, -0.125))
