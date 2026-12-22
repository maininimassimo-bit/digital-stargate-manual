import unittest

from tools.scientific_transients.exposure_bounds import offset_ranges
from tools.scientific_transients.exposure_stamp import parse, from_header


class Header(dict):
    def count(self, key):
        return 2 if self.get("duplicate") == key else int(key in self)


def card(seconds=1):
    return Header({"DATE-OBS": "1970-01-01T00:00:00.0000007Z", "EXPTIME": seconds})


def read(h):
    return from_header(h, "a"*64, (0, 0), (10_000_000, 10_000_000),
                       extra_stamp_error=0, duration_error=0)


class Tests(unittest.TestCase):
    def test_digits(self):
        for i in range(8):
            digits = "1234567"[:i]
            h = Header({"DATE-OBS": "1970-01-01T00:00:00" + ("."+digits if i else ""),
                        "TIMESYS": "UTC"})
            stamp = parse(h)
            self.assertEqual(stamp.ticks(), int(digits.ljust(7, "0")))
            self.assertEqual(stamp.resolution_100ns, 10**(7-i))

    def test_rollover(self):
        for i in range(10):
            for time in ("1969-12-31T23:59:59.999999{}Z", "1970-01-01T01:29:59.999999{}+01:30",
                         "1969-12-31T19:59:59.999999{}-04:00"):
                self.assertEqual(parse(Header({"DATE-OBS": time.format(i)})).ticks(), i-10)

    def test_zone_and_calendar(self):
        for value in ("1970-01-01T00:00:00", "1970-01-01T00:00:00-00:00",
                      "1970-01-01T00:00:00+00:60", "1970-01-01T00:00:00.12345678Z",
                      "1970-02-29T00:00:00Z", "0001-01-01T00:00:00+01:00",
                      "9999-12-31T23:59:59-01:00", "2016-12-31T23:59:60Z", None):
            with self.assertRaises(ValueError):
                parse(Header({"DATE-OBS": value}))
        for zone, scale in (("+01:00", "UTC"), ("Z", "TAI"), ("", "UT")):
            with self.assertRaises(ValueError):
                parse(Header({"DATE-OBS": "1970-01-01T00:00:00"+zone, "TIMESYS": scale}))

    def test_duplicate_and_missing(self):
        for key in ("DATE-OBS", "TIMESYS", "EXPTIME"):
            with self.assertRaises(ValueError):
                read(Header(card(), TIMESYS="UTC", duplicate=key))
        for key in ("DATE-OBS", "EXPTIME"):
            h = card()
            del h[key]
            with self.assertRaises(ValueError):
                read(h)

    def test_duration(self):
        for v in (0, -1, True, 1e-8, float("nan"), float("inf"), "1", 10**12):
            with self.assertRaises(ValueError):
                read(card(v))
        self.assertEqual(read(card(1e-7)).duration, 1)
        self.assertEqual(read(card(15.233)).duration, 152330000)

    def test_joint(self):
        self.assertEqual(offset_ranges([read(card())], (-10, 10), 0), ((6, 8),))
        self.assertIsNone(offset_ranges([read(card(1.0000001))], (-10, 10), 0))
        for a,b in ((-1, 0), (0, -1), (False, 0), (0, 10_000_000)):
            with self.assertRaises(ValueError):
                from_header(card(), "a"*64, (0, 0), (1, 1), extra_stamp_error=a, duration_error=b)
