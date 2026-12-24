import math
import unittest

from tools.scientific_transients.local_contrast import local_peak_fraction


class LocalContrastTests(unittest.TestCase):
    def setUp(self):
        self.stamp = [[-3.0] * 13 for _ in range(13)]
        self.valid = [[True] * 13 for _ in range(13)]

    def score(self):
        return local_peak_fraction(self.stamp, self.valid, 100)

    def test_isolated_and_spread(self):
        self.stamp[6][6] += 8
        self.assertEqual(self.score(), 1)
        for i in (5, 7):
            self.stamp[6][i] += 4
        self.stamp[5][6] -= 50
        self.assertEqual(self.score(), 0.5)

    def test_window_edges(self):
        for row in (4, 8):
            for col in (4, 8):
                self.stamp[row][col] += 8
                self.stamp[row][col + 1] += 2
                self.assertAlmostEqual(self.score(), 0.8)
                self.stamp[row][col] -= 8
                self.stamp[row][col + 1] -= 2

    def test_tie_break(self):
        for row, col in [(4, 4), (8, 4), (8, 8)]:
            self.stamp[row][col] += 9
        self.stamp[9][9] += 3
        self.assertEqual(self.score(), 0.75)

    def test_no_central_excess(self):
        self.stamp[2][6] = 50
        self.assertIsNone(self.score())

    def test_mask_and_saturation_anywhere(self):
        self.stamp[5][6] = 20
        self.valid[0][0] = False
        self.assertIsNone(self.score())
        self.valid[0][0] = True
        self.stamp[12][0] = 100
        self.assertIsNone(self.score())

    def test_invalid_inputs(self):
        self.stamp[2][2] = math.nan
        with self.assertRaisesRegex(ValueError, 'PIXEL'):
            self.score()
        with self.assertRaisesRegex(ValueError, 'SHAPE'):
            local_peak_fraction([], self.valid, 100)
