import math
import unittest

from tools.scientific_transients.acs_profile import pixel_support, profile_scores


def measure(values, errors=None, usable=None, profile=None):
    return profile_scores(values, [1.] * 49 if errors is None else errors,
                          [True] * 49 if usable is None else usable,
                          [1 / 49] * 49 if profile is None else profile)


class TestProfile(unittest.TestCase):
    def test_any_impulse(self):
        for i in range(49):
            data = [0.] * 49
            data[i] = 100
            result = pixel_support(data, [1.] * 49, [True] * 49, [1 / 49] * 49)
            self.assertTrue(result["above"])
            self.assertFalse(result["supported"])
            self.assertEqual(result["minimum"], 0)
            self.assertEqual(measure(data)["supported"], i != 24)

    def test_support_with_missing_center(self):
        mask = [True] * 49
        mask[24] = False
        data = [1.] * 49
        data[24] = math.nan
        result = pixel_support(data, [1.] * 49, mask, [1 / 49] * 49)
        self.assertAlmostEqual(result["minimum"], math.sqrt(47))
        self.assertTrue(result["supported"])
        self.assertFalse(result["centerUsable"])

    def test_loss_of_energy(self):
        weights = [1.] + [0.] * 48
        self.assertIsNone(pixel_support([10.] * 49, [1.] * 49, [True] * 49, weights))
        weights[1] = 1e-25
        result = pixel_support([10.] * 49, [1.] * 49, [True] * 49, weights)
        self.assertAlmostEqual(result["minimum"], 10.)

    def test_multiple_contaminated_pixels_can_pass(self):
        data = [100., 100.] + [0.] * 47
        result = pixel_support(data, [1.] * 49, [True] * 49, [1 / 49] * 49)
        self.assertTrue(result["supported"])

    def test_isolated_impulse(self):
        data = [0.] * 49
        data[24] = 100
        result = measure(data)
        self.assertAlmostEqual(result["full"], 100 / 7)
        self.assertTrue(result["above"])
        self.assertEqual(result["wings"], 0)
        self.assertFalse(result["supported"])

    def test_distributed_and_scaled(self):
        for scale in (1, 10):
            result = measure([scale] * 49, [scale] * 49)
            self.assertAlmostEqual(result["full"], 7)
            self.assertAlmostEqual(result["wings"], math.sqrt(48))
            self.assertTrue(result["supported"])

    def test_mask(self):
        good = [True] * 49
        good[24] = False
        data = [1.] * 49
        data[24] = math.nan
        result = measure(data, usable=good)
        self.assertFalse(result["centerUsable"])
        self.assertEqual(result["full"], result["wings"])
        with self.assertRaises(ValueError):
            measure(data)

    def test_coverage_and_energy(self):
        self.assertIsNone(measure([1] * 49, usable=[True] * 24 + [False] * 25))
        self.assertIsNotNone(measure([1] * 49, usable=[True] * 25 + [False] * 24))
        self.assertIsNone(measure([1] * 49, profile=[0] * 24 + [1] + [0] * 24))

    def test_invalid(self):
        for kwargs in (dict(errors=[0] * 49), dict(errors=[math.inf] * 49),
                       dict(usable=[1] * 49), dict(profile=[1] * 49),
                       dict(profile=[-1] + [2] + [0] * 47), dict(errors=[])):
            with self.assertRaises(ValueError):
                measure([1] * 49, **kwargs)
