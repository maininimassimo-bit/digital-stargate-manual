import unittest

from tools.scientific_transients.acs_lineage import calibration_groups


def sample():
    return [dict(science=[f"j{i:07d}{n}" for n in range(3)],
                 bias=[f"jb{i:07d}"], dark=[f"jd{i:07d}"]) for i in range(4)]


class CalibrationGroupsTest(unittest.TestCase):
    def test_components(self):
        rows = sample()
        rows[1]["bias"] += rows[0]["bias"]
        rows[2]["dark"] += rows[1]["dark"]
        report = calibration_groups(rows)
        self.assertEqual(report["groups"], [[0, 1, 2], [3]])
        self.assertEqual(report["sharedCalibrationInputs"], 2)
        self.assertEqual(report["distinctCalibrationInputs"], 8)
        self.assertFalse(report["independenceVerified"])
        self.assertFalse(report["qualified"])

    def test_one_input_shared_four_times(self):
        rows = sample()
        for row in rows:
            row["bias"].append("jshared01")
        result = calibration_groups(rows)
        self.assertEqual(result["groups"], [[0, 1, 2, 3]])
        self.assertEqual(result["sharedCalibrationInputs"], 1)

    def test_disjoint_not_qualified(self):
        report = calibration_groups(sample())
        self.assertEqual(report["groups"], [[0], [1], [2], [3]])
        self.assertFalse(report["independenceVerified"])

    def test_conflicts(self):
        for a, b in (("bias", "dark"), ("dark", "bias"), ("dark", "science"),
                     ("science", "science")):
            rows = sample()
            rows[1][a][0] = rows[0][b][0]
            with self.assertRaises(ValueError):
                calibration_groups(rows)

    def test_invalid(self):
        for value in (None, [], ["j00000001"] * 2, ["J00000001"], [42], ["j00000001.fits"]):
            rows = sample()
            rows[1]["dark"] = value
            with self.assertRaises(ValueError):
                calibration_groups(rows)
        for value in ([], [{}], [dict(sample()[0], science=["j00000001"])]):
            with self.assertRaises(ValueError):
                calibration_groups(value)
