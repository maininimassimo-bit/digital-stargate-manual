import unittest

from tools.scientific_transients.campaign_clock import audit_triplet
from tools.scientific_transients.confirmatory_campaign import input_blockers


def fixture():
    pairs = []
    for day in range(3):
        cards = {"DATE-OBS": f"2000-01-0{day+1}T12:00:00",
                 "MJD-OBS": f"{51544+day}.5", "TIMESYS": "UTC",
                 "UTSTART": "12:00:00", "UTSTOP": "12:00:30", "EXPTIME": "30"}
        pairs.append((cards, cards.copy()))
    return pairs


class ClockTests(unittest.TestCase):
    def test_exact_agreement_is_not_verification(self):
        result = audit_triplet(fixture())
        self.assertTrue(result["separated"])
        self.assertEqual(result["gapNs"], [86370 * 10**9] * 2)
        self.assertEqual(result["timeStatus"], "UNKNOWN")
        self.assertIsNone(result["acquiredUTC"])
        frames = [dict(sha256=str(i), exposureRef=str(i), role="SCIENCE",
                       bandpassSha256="b", calibration="VERIFIED_FOR_DECLARED_MODEL",
                       uncertainty="COMPLETE_FOR_DECLARED_MODEL",
                       timeStatus=result["timeStatus"], acquiredUTC=result["acquiredUTC"])
                  for i in range(3)]
        self.assertEqual(input_blockers(dict(frames=frames, purpose="CONFIRMATORY_RESERVED_REAL")),
                         ["ACQUISITION_TIME_NOT_VERIFIED"])

    def test_signed_nanoseconds_and_decimal_equivalence(self):
        pairs = fixture()
        for c in pairs[0]:
            c.update(UTSTART="12:00:00.000000001", **{"MJD-OBS": "51544.500000001"})
        pairs[0][1]["EXPTIME"] = "30.0000000"
        result = audit_triplet(pairs)
        self.assertEqual(result["frames"][0],
                         dict(startMinusDateNs=1, startMinusMjdNs=-86399,
                              shutterMinusExposureNs=-1))
        self.assertEqual(result["gapNs"][0], 86370 * 10**9 - 86400)

    def test_order_and_overlap(self):
        pairs = fixture()
        self.assertFalse(audit_triplet(pairs[::-1])["separated"])
        pairs[1] = pairs[0]
        self.assertFalse(audit_triplet(pairs)["separated"])

    def test_no_silent_repair(self):
        for key, value in [("MJD-OBS", "51545"), ("EXPTIME", "NaN"),
                           ("EXPTIME", "0"), ("UTSTART", "23:59:60"),
                           ("UTSTOP", "00:00:01"), ("TIMESYS", "TAI"),
                           ("DATE-OBS", "2000-02-31T12:00:00"),
                           ("UTSTART", "12:00:00.1234567890"), ("EXPTIME", True)]:
            pairs = fixture()
            for c in pairs[0]:
                c[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                audit_triplet(pairs)

    def test_missing_extra_or_changed_card(self):
        for method in ("missing", "extra", "changed"):
            pairs = fixture()
            c = pairs[1][1]
            if method == "missing":
                del c["UTSTOP"]
            elif method == "extra":
                c["DATE_OBS"] = c["DATE-OBS"]
            else:
                c["UTSTART"] = "12:00:01"
            with self.assertRaises(ValueError):
                audit_triplet(pairs)

    def test_shape(self):
        for bad in (None, [], fixture()[:2], [None] * 3, [({}, {})] * 3):
            with self.assertRaises(ValueError):
                audit_triplet(bad)
