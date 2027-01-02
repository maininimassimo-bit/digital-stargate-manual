import unittest

from .nina_timing import inspect_qhy, SoftwareTiming


class TimingTests(unittest.TestCase):
    def setUp(self):
        start = "2026-03-31T23:59:59.9999999"
        self.cards = [("DATE-OBS", start), ("DATE-AVG", "2026-04-01T00:00:00.0000001"),
                      ("EXPTIME", "2.0"), ("EXPOSURE", "2.000")]
        self.props = [("Observation:Time:Start", start), ("Instrument:ExposureTime", "2"),
                      ("XISF:CreationTime", "2026-04-01T00:00:01.0000000Z")]

    def test_midnight_and_odd_tick(self):
        self.assertEqual(inspect_qhy(self.cards, self.props),
                         SoftwareTiming(20000000, -19999996, (4, 5), (9999996, 9999997)))

    def test_every_field_required_once(self):
        for seq in (self.cards, self.props):
            for i in range(len(seq)):
                item = seq.pop(i)
                with self.assertRaises(ValueError):
                    inspect_qhy(self.cards, self.props)
                seq.insert(i, item)
                seq.append(item)
                with self.assertRaises(ValueError):
                    inspect_qhy(self.cards, self.props)
                seq.pop()

    def test_invalid_inputs(self):
        for seq, i, bad in [
            (self.cards, 1, "2026-03-31T23:59:59.9999998"),
            (self.cards, 1, "2026-04-01T00:00:00.123456"),
            (self.cards, 1, "2026-04-31T00:00:00.1234567"),
            (self.props, 0, self.cards[1][1]),
            (self.props, 2, self.cards[1][1]),
            (self.props, 1, "1.9999999"),
            (self.cards, 2, "2e0"), (self.cards, 3, 2), (self.cards, 3, "NaN"),
        ]:
            old = seq[i]
            seq[i] = (old[0], bad)
            with self.assertRaises(ValueError):
                inspect_qhy(self.cards, self.props)
            seq[i] = old

    def test_signed_lag(self):
        self.props[2] = ("XISF:CreationTime", self.cards[0][1] + "Z")
        self.assertEqual(inspect_qhy(self.cards, self.props).creation_lag, (-5, -4))
