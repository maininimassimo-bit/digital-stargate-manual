import unittest

from tools.scientific_transients.acs_clock import compare_exposure


def sample(**changes):
    values = dict(expstart="5.610899863034E+04", expend="56109.00269321",
                  exptime="350.000000", catalogue_start="56108.99861876599",
                  catalogue_end="56109.00268125")
    return compare_exposure(**{**values, **changes})


class TestAcsClock(unittest.TestCase):
    def test_midnight_preserves_residual(self):
        row = sample()
        self.assertEqual(row["nominalStartDeltaPs"], 999994464000)
        self.assertEqual(row["modeledStartDeltaPs"], 1375698010)
        self.assertEqual(row["modeledEndDeltaPs"], 1033344000000)
        self.assertEqual(row["catalogueSpanMinusExposurePs"], 999999698010)
        self.assertTrue(row["crossesMidnight"])
        self.assertTrue(row["crossesLeapBoundary"])
        self.assertEqual(row["timeStatus"], "UNKNOWN")
        self.assertIsNone(row["acquiredUTC"])

    def test_half_day(self):
        for day in (56000, 56108, 56109, 57203, 57753, 59999):
            row = sample(expstart=f"{day}.5", expend=f"{day}.75",
                         catalogue_start=f"{day}.5", catalogue_end=f"{day}.75",
                         exptime="21600")
            delta = -500000000000 if day in (56108, 57203, 57753) else 0
            self.assertEqual(row["modeledStartDeltaPs"], delta)
            self.assertEqual(row["modeledEndDeltaPs"], 3 * delta // 2)
            self.assertEqual(row["fitsSpanMinusExposurePs"], 0)
            self.assertFalse(row["crossesLeapBoundary"])
            self.assertEqual(row["timeStatus"], "UNKNOWN")

    def test_ordinary_rollover(self):
        row = sample(expstart="57100.999", expend="57101.001",
                     catalogue_start="57100.999", catalogue_end="57101.001",
                     exptime="172.8")
        self.assertTrue(row["crossesMidnight"])
        self.assertFalse(row["crossesLeapBoundary"])
        self.assertEqual(row["catalogueSpanMinusExposurePs"], 0)

    def test_invalid_inputs(self):
        for changes in (dict(expstart="55999"), dict(expend="60000"),
                        dict(catalogue_start="56109.001"), dict(exptime="0"),
                        dict(exptime="86400"), dict(expend="56109.99999"),
                        dict(catalogue_end="56109.99999"),
                        dict(expend="56108.9", catalogue_end="56108.8"),
                        dict(expend="56108.9999", catalogue_end="56108.7")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                sample(**changes)

    def test_never_accept_rounded_floats(self):
        for value in (56108.99, True, None, "NaN", "56108.0000000000001",
                      "56108/1", " 56108", "1E+10000000", "５６１０８"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "FORMAT"):
                sample(expstart=value)
